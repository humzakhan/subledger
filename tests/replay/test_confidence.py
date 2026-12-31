"""Replay confidence acceptance using synthetic rows and a CPU stand-in for embedding."""

import csv
import json
import math
from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path
from string import ascii_lowercase
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest
from safetensors.numpy import save_file

from subledger.api import replay, replay_confidence
from subledger.api.batch import RunEntry
from subledger.api.models import RunStartRequest
from subledger.api.run import Prepared, Step
from subledger.backends.base import ArtifactManifest, Predictor
from subledger.backends.confidence import CorrectnessFit, RankedPrediction, fit_correctness
from subledger.backends.lookup_first import lookup_first_dev
from subledger.backends.threshold import select_threshold
from subledger.backends.torch_common import embedding
from subledger.backends.torch_common.method import ClassifierPredictor, ModelConfig
from subledger.backends.torch_common.weights import Weights
from subledger.core.ids import canonical_json, sha256_bytes
from subledger.core.types import JsonValue
from subledger.data.models import MaterializedSets
from subledger.registry.loader import load_registry
from subledger.replay.confidence import inner_split
from subledger.storage.parquet import read_parquet
from subledger.storage.project import Project
from subledger.storage.runs import RunRecord, RunStore
from subledger.testing.project import make_project
from tests.cli.conftest import TASK, Cli, LockedProject, write_task
from tests.replay.test_run import _replay

_OPTION = "fallback_confidence: top_gap_logistic_v1"


def _folder(project: LockedProject, report: Mapping[str, Any]) -> Path:
    return RunStore(Project.open(project.root)).get(report["run_id"]).run_dir


def test_req_016_25_option_and_legacy_resume(months_project: LockedProject) -> None:
    """The opt-in has its own identity. The pre-option config can still resume."""
    report = _replay(months_project)
    config = json.loads((_folder(months_project, report) / "config.json").read_bytes())
    old_entry = {
        "rung": "tfidf_logreg", "backend": None, "seed": 1337, "params": {},
        "lookup_first": True, "name": "lookup", "blend": None,
    }  # fmt: skip
    assert config["entries"][1] == old_entry
    expected = sha256_bytes(
        canonical_json(
            {key: value for key, value in old_entry.items() if key not in ("name", "seed")}
        )
    )
    assert report["entries"][1]["settings_hash"] == expected
    assert _replay(months_project, "--resume", report["run_id"]) == report
    assert RunEntry.model_validate(old_entry).fallback_confidence is None

    file = months_project.root / "candidates.yaml"
    file.write_text(f"runs:\n- lookup_first: true\n  {_OPTION}\n", encoding="utf-8")
    for noun in (("run", "batch"), ("replay", "run")):
        result = months_project.run(
            *noun, "--task", TASK, "--dataset", months_project.dataset_id, "--file", str(file)
        )
        assert result.error_code == "E_VALIDATION"


def test_req_016_26_inner_fit_and_raw_fallback() -> None:
    """The inner prefix, inner tune and correctness block use disjoint months."""
    rows = [
        ("correctness", "2025-01-01", "travel"),
        ("tune", "2024-12-29", "travel"),
        ("prefix1", "2024-10-30", "food"),
        ("prefix2", "2024-11-30", "travel"),
        ("correctness2", "2025-01-29", "food"),
    ]
    split = inner_split(rows)
    assert split is not None
    assert set(split.train_ids) == {"prefix1", "prefix2"}
    assert split.tune_ids == ("tune",)
    assert set(split.fit_ids) == {"correctness", "correctness2"}
    assert inner_split([row for row in rows if row[0] != "tune"]) is None
    assert inner_split([row for row in rows if row[0] != "prefix2"]) is None
    low = RankedPrediction(("food", "travel", "tax"), 0.42, 0.03)
    high = RankedPrediction(("travel", "food", "tax"), 0.91, 0.86)
    for examples in ([], [(high, True)], [(low, False), (high, False)]):
        fit = fit_correctness(examples)
        assert fit.scores([high]) == [high.confidence]
        assert fit.status != "fitted"
    examples = [(low, False), (high, True)] * 8
    fit = fit_correctness(examples)
    assert (fit.status, fit.correct, fit.incorrect) == ("fitted", 8, 8)
    low_score, high_score = fit.scores([low, high])
    assert low_score < high_score
    assert high_score != high.confidence
    assert fit_correctness(examples).scores([low, high]) == [low_score, high_score]


class _RankedBase:
    """The normal CPU model supplies the raw label and confidence for this test."""

    def __init__(self, model: Predictor) -> None:
        self._model = model

    def predict_ranked(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[RankedPrediction]:
        found: list[RankedPrediction] = []
        for item in self._model.predict(inputs):
            label = str(item["label"])
            confidence = float(str(item["confidence"]))
            other = next(label_ for label_ in self._model.manifest.labels if label_ != label)
            found.append(RankedPrediction((label, other), confidence, max(0.0, 2 * confidence - 1)))
        return found


@pytest.fixture
def paired_replay(cli: Cli, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> LockedProject:
    # Alternate genuinely recurring descriptions with unique payees. A label word carries
    # signal for the CPU stand-in, but is wrong on some model-routed rows each month.
    source = tmp_path / "paired.csv"
    labels = ("alpha", "bravo")
    with source.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("date", "description", "category"))
        for i in range(14 * 60):
            year, month = divmod(i // 60, 12)
            day = date(2022 + year, month + 1, 1 + i % 28)
            truth = labels[(i // 2) % 2]
            if i % 2 == 0:
                description = f"{truth} shop {ascii_lowercase[i // 4 % 7]} {i}"
            else:
                clue = labels[labels.index(truth) ^ (i % 5 == 0)]
                unique = "".join(ascii_lowercase[i // 26**p % 26] for p in range(3))
                description = f"{clue} {clue} {clue} unique {unique}"
            writer.writerow((day.isoformat(), description, truth))
    root = make_project(tmp_path, name="paired").root
    write_task(root, labels, "local_only")
    carved = cli(
        "data", "carve", "--task", TASK, str(source), "--provenance", "synthetic",
        "--project", str(root), "--json",
    )  # fmt: skip
    assert carved.code == 0, carved.stdout
    (root / "candidates.yaml").write_text(
        "runs:\n- name: reference\n  rung: embedding_head\n  lookup_first: true\n"
        f"- name: trust\n  rung: embedding_head\n  lookup_first: true\n  {_OPTION}\n",
        encoding="utf-8",
    )
    prepare = replay.prepare_run
    train = replay.train_steps

    def prepare_on_cpu(request: RunStartRequest) -> Prepared:
        ready = prepare(request.model_copy(update={"rung": "tfidf_logreg", "backend": "local-cpu"}))
        base = replace(ready.models[0], method=request.rung)
        return replace(ready, steps=(*ready.steps[:-1], base))

    def train_on_cpu(
        ready: Prepared, record: RunRecord, steps: Sequence[Step],
        sets: MaterializedSets, artifacts: Path,
    ) -> Any:  # fmt: skip
        cpu_steps = [
            replace(step, method="tfidf_logreg") if step.method == "embedding_head" else step
            for step in steps
        ]
        return train(ready, record, cpu_steps, sets, artifacts)

    monkeypatch.setattr(replay, "prepare_run", prepare_on_cpu)
    monkeypatch.setattr(replay, "train_steps", train_on_cpu)
    monkeypatch.setattr(
        replay_confidence,
        "load_ranked_predictor",
        lambda path: _RankedBase(replay.load_predictor(path)),
    )
    return LockedProject(root, carved.envelope["data"]["ds_id"], cli, carved)


def _check_multiclass_head(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Use the real head and replace its encoder with two fixed vectors."""
    model = load_registry().get("qwen3-embedding-0.6b")
    config = ModelConfig(
        base_model=model.id,
        revision=str(model.revision),
        text_fields=["text"],
        classes=["a", "c", "b", "d", "e", "f"],
        max_length=4,
        batch_size=2,
    )
    tensors = {
        "coef": np.array([[1, 0], [2, 1], [2, 0], [0, 4], [-1, 0], [-2, -2]], dtype=np.float32),
        "intercept": np.zeros(6, dtype=np.float32),
    }
    save_file(tensors, tmp_path / embedding.HEAD_WEIGHTS_FILE)
    encoder = SimpleNamespace(embed=lambda *_args, **_kwargs: np.eye(2, dtype=np.float32))
    monkeypatch.setattr(embedding, "Encoder", lambda *_: encoder)
    head = embedding.EMBEDDING_HEAD.load(tmp_path, config, Weights(model, tmp_path), "cpu")
    predictor = ClassifierPredictor(ArtifactManifest.model_construct(), head)
    inputs: list[dict[str, JsonValue]] = [{"text": "synthetic first"}, {"text": "synthetic second"}]
    first, second = predictor.predict_ranked(inputs)
    assert first.labels == ("c", "b", "a", "d", "e")
    assert first.gap == 0.0
    assert second.labels == ("d", "c", "a", "b", "e")
    assert second.gap == pytest.approx(
        (math.exp(4) - math.exp(1)) / (math.exp(4) + math.exp(1) + 3 + math.exp(-2))
    )
    assert predictor.predict(inputs) == [
        {"label": answer.labels[0], "confidence": answer.confidence} for answer in (first, second)
    ]


def test_req_016_27_routing_labels_and_threshold(
    paired_replay: LockedProject,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """The outer threshold receives all canonical dev labels, including lookup score 1.0."""
    _check_multiclass_head(tmp_path, monkeypatch)
    expected: list[list[tuple[bool, bool]]] = []
    selected: list[float | None] = []
    fit_window = replay.fit_window
    fit_calls = 0

    def raw_first(*args: Any) -> CorrectnessFit:
        nonlocal fit_calls
        fit_calls += 1
        fit = fit_window(*args)
        return CorrectnessFit(None, "one_outcome", fit.correct, 0) if fit_calls == 1 else fit

    def dev(*args: Any) -> Any:
        rows = lookup_first_dev(*args)
        expected.append(
            [(lookup, prediction.label == row.label) for row, prediction, lookup in rows]
        )
        return rows

    def threshold(outcomes: Sequence[tuple[float, bool]], limit: str) -> float | None:
        assert len(outcomes) == len(expected[-1])
        assert any(lookup for lookup, _ in expected[-1])
        for (score, correct), (lookup, was_correct) in zip(outcomes, expected[-1], strict=True):
            assert correct == was_correct
            if lookup:
                assert score == 1.0
        chosen = select_threshold(outcomes, limit)
        selected.append(chosen)
        return chosen

    monkeypatch.setattr(replay_confidence, "lookup_first_dev", dev)
    monkeypatch.setattr(replay_confidence, "select_threshold", threshold)
    monkeypatch.setattr(replay, "fit_window", raw_first)
    report = _replay(paired_replay)
    assert report["failures"] == []
    assert len(selected) == len(report["months"]) - 1
    thresholds = dict(zip(report["months"][1:], selected, strict=True))
    rows = read_parquet(_folder(paired_replay, report) / "replay" / "predictions.parquet").rows
    reference = {(row["month"], row["row_id"]): row for row in rows if row["entry"] == "reference"}
    for row in (row for row in rows if row["entry"] == "trust"):
        same = reference[row["month"], row["row_id"]]
        assert row["label"] == same["label"]
        assert row["raw_confidence"] == same["confidence"]
        assert (same["confidence"] == "1.0") == (row["route"] == "lookup")
        if row["month"] == report["months"][0]:
            assert row["fit_status"] == "one_outcome"
            assert row["confidence"] == same["confidence"]
            assert row["filed"] == same["filed"]
        else:
            cutoff = thresholds[row["month"]]
            assert row["threshold"] == (None if cutoff is None else repr(cutoff))
            assert row["filed"] == int(
                cutoff is not None and float(str(row["confidence"])) >= cutoff
            )
        if row["route"] == "lookup":
            assert row["confidence"] == "1.0"
        else:
            assert row["probability_gap"] is not None


def test_req_016_28_paired_replay_and_resume(
    paired_replay: LockedProject,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The CLI compares one seed on equal months and can rebuild a missing checkpoint."""
    calls: list[tuple[dict[str, str], dict[str, str]]] = []
    fit_rows: list[set[str]] = []
    train = replay.train_steps
    fit_window = replay.fit_window

    def observe_fit(
        artifacts: Path,
        model: str,
        inputs: Sequence[Mapping[str, JsonValue]],
        truths: Sequence[str],
    ) -> CorrectnessFit:
        fit_rows.append({str(item["description"]) for item in inputs})
        return fit_window(artifacts, model, inputs, truths)

    def spy(
        ready: Prepared, record: RunRecord, steps: Sequence[Step],
        sets: MaterializedSets, artifacts: Path,
    ) -> Any:  # fmt: skip
        found: list[dict[str, str]] = []
        for path in (sets.train_path, sets.dev_path):
            rows = read_parquet(path, ["input_json"]).rows
            inputs = [json.loads(str(row["input_json"])) for row in rows]
            found.append({item["description"]: item["date"][:7] for item in inputs})
        calls.append((found[0], found[1]))
        return train(ready, record, steps, sets, artifacts)

    monkeypatch.setattr(replay, "train_steps", spy)
    monkeypatch.setattr(replay, "fit_window", observe_fit)
    report = _replay(paired_replay)
    assert report["failures"] == []
    first, second = report["entries"]
    assert first["seed"] == second["seed"]
    assert first["settings_hash"] != second["settings_hash"]
    assert [item["month"] for item in first["windows"]] == [
        item["month"] for item in second["windows"]
    ]
    n = len(report["months"])
    assert len(calls) == 3 * n
    for index, (inner, outer) in enumerate(zip(calls[n::2], calls[n + 1 :: 2], strict=True)):
        inner_train_rows, inner_tune_rows = inner
        outer_train_rows, outer_tune_rows = outer
        fit_train, inner_tune = (set(rows.values()) for rows in inner)
        outer_train, outer_tune = (set(rows.values()) for rows in outer)
        fit_month = max(outer_train)
        assert fit_rows[index] == {
            key for key, month in outer_train_rows.items() if month == fit_month
        }
        assert fit_rows[index].isdisjoint(inner_train_rows.keys() | inner_tune_rows.keys())
        assert fit_rows[index].isdisjoint(outer_tune_rows)
        assert len(inner_tune) == 1
        assert max(fit_train) < min(inner_tune) < max(outer_train) < min(outer_tune)
        assert max(outer_tune) < report["months"][index]
        assert fit_train | inner_tune < outer_train

    folder = _folder(paired_replay, report) / "replay"
    diagnostics = (folder / "confidence.json").read_bytes()
    for item in json.loads(diagnostics):
        assert item["fit_status"] == "fitted"
        assert item["fit_correct"] > 0
        assert item["fit_incorrect"] > 0
        assert 0 <= item["top3_correct"] <= item["top5_correct"] <= item["model_rows"]
    predictions = (folder / "predictions.parquet").read_bytes()
    sorted((folder / "windows").glob("e2-*.parquet"))[-1].unlink()
    assert _replay(paired_replay, "--resume", report["run_id"]) == report
    assert (folder / "predictions.parquet").read_bytes() == predictions
    assert (folder / "confidence.json").read_bytes() == diagnostics
