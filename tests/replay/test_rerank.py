"""Replay category rerank acceptance using synthetic rows and a CPU stand-in for embedding.

The synthetic label of a one-off row is the combination of two words. A linear base cannot learn
it, and the nearest earlier rows show it, so a rerank that works changes wrong labels to right.
"""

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

from subledger.api import replay, replay_rerank
from subledger.api.models import RunStartRequest
from subledger.api.run import Prepared, Step
from subledger.backends.base import ArtifactManifest, Predictor
from subledger.backends.confidence import RankedPrediction
from subledger.backends.rerank import ExampleIndex, RerankFit, fit_rerank
from subledger.backends.threshold import select_threshold
from subledger.backends.torch_common import embedding
from subledger.backends.torch_common.method import ClassifierPredictor, ModelConfig
from subledger.backends.torch_common.weights import Weights
from subledger.core.ids import canonical_json, sha256_bytes
from subledger.core.types import JsonValue
from subledger.data.models import MaterializedSets
from subledger.registry.loader import load_registry
from subledger.storage.parquet import read_parquet
from subledger.storage.project import Project
from subledger.storage.runs import RunRecord, RunStore
from subledger.testing.project import make_project
from tests.cli.conftest import TASK, Cli, LockedProject, write_task
from tests.replay.test_run import _replay

_OPTION = "category_rerank: top5_neighbour_logit_v1"
_OTHER = "fallback_confidence: top_gap_logistic_v1"
_ENTRY = "  rung: embedding_head\n  lookup_first: true\n"
_COLOURS = ("crimson", "turquoise")
_SHAPES = ("circle", "pentagon")


def _folder(project: LockedProject, report: Mapping[str, Any]) -> Path:
    return RunStore(Project.open(project.root)).get(report["run_id"]).run_dir


def _rows(project: LockedProject, report: Mapping[str, Any]) -> list[dict[str, object]]:
    return read_parquet(_folder(project, report) / "replay" / "predictions.parquet").rows


class _RankedBase:
    """The normal CPU model supplies the labels and the probabilities."""

    def __init__(self, model: Predictor) -> None:
        self._model = model

    def predict_ranked(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[RankedPrediction]:
        found: list[RankedPrediction] = []
        for item in self._model.predict(inputs):
            label = str(item["label"])
            top = float(str(item["confidence"]))
            other = next(name for name in self._model.manifest.labels if name != label)
            scores = (top, max(0.0, 1 - top))
            found.append(RankedPrediction((label, other), top, max(0.0, 2 * top - 1), scores))
        return found


@pytest.fixture
def paired(cli: Cli, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> LockedProject:
    source = tmp_path / "paired.csv"
    labels = ("alpha", "bravo")
    with source.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("date", "description", "category"))
        for i in range(14 * 60):
            year, month = divmod(i // 60, 12)
            day = date(2022 + year, month + 1, 1 + i % 28)
            if i % 2 == 0:  # a payee that returns, which the lookup answers
                shop = i // 2 % 6
                writer.writerow(
                    (day.isoformat(), f"regular {'abcdef'[shop]} {i}", labels[shop % 2])
                )
                continue
            first, second = i // 2 // 2 % 2, i // 2 % 2
            unique = "".join(ascii_lowercase[i // 26**p % 26] for p in range(3))
            text = f"{_COLOURS[first]} {unique} {_SHAPES[second]}"
            writer.writerow((day.isoformat(), text, labels[first ^ second]))
    root = make_project(tmp_path, name="paired").root
    write_task(root, labels, "local_only")
    carved = cli(
        "data", "carve", "--task", TASK, str(source), "--provenance", "synthetic",
        "--project", str(root), "--json",
    )  # fmt: skip
    assert carved.code == 0, carved.stdout
    (root / "candidates.yaml").write_text(
        f"runs:\n- name: reference\n{_ENTRY}- name: rerank\n{_ENTRY}  {_OPTION}\n",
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

    def load(path: Path) -> _RankedBase:
        return _RankedBase(replay.load_predictor(path))

    monkeypatch.setattr(replay, "prepare_run", prepare_on_cpu)
    monkeypatch.setattr(replay, "train_steps", train_on_cpu)
    monkeypatch.setattr(replay_rerank, "load_ranked_predictor", load)
    monkeypatch.setattr("subledger.api.replay_confidence.load_ranked_predictor", load)
    return LockedProject(root, carved.envelope["data"]["ds_id"], cli, carved)


def test_req_016_29_option_identity_and_refusals(paired: LockedProject) -> None:
    """The option has its own identity and leaves the other entries as they were."""
    file = paired.root / "candidates.yaml"
    file.write_text(
        f"runs:\n- name: reference\n{_ENTRY}- name: trust\n{_ENTRY}  {_OTHER}\n"
        f"- name: rerank\n{_ENTRY}  {_OPTION}\n",
        encoding="utf-8",
    )
    report = _replay(paired)
    assert report["failures"] == []
    config = json.loads((_folder(paired, report) / "config.json").read_bytes())
    before = {
        "rung": "embedding_head", "backend": None, "seed": 1337, "params": {},
        "lookup_first": True, "name": "reference", "blend": None,
    }  # fmt: skip
    trust = before | {"name": "trust", "fallback_confidence": "top_gap_logistic_v1"}
    rerank = before | {"name": "rerank", "category_rerank": "top5_neighbour_logit_v1"}
    assert config["entries"] == [before, trust, rerank]
    for item, entry in zip(report["entries"], (before, trust, rerank), strict=True):
        hashed = {key: value for key, value in entry.items() if key not in ("name", "seed")}
        assert item["settings_hash"] == sha256_bytes(canonical_json(hashed))

    data = ("--task", TASK, "--dataset", paired.dataset_id, "--file", str(file))
    for keys in (_OPTION, _OTHER, "category_rerank: null", "fallback_confidence: null"):
        file.write_text(f"runs:\n- {keys}\n  lookup_first: true\n", encoding="utf-8")
        assert paired.run("run", "batch", *data).error_code == "E_VALIDATION"
    for refused in (
        f"runs:\n- rung: embedding_head\n  lookup_first: true\n  {_OPTION}\n  {_OTHER}\n",
        f"runs:\n- lookup_first: true\n  {_OPTION}\n",  # not an embedding head
        f"runs:\n- rung: embedding_head\n  {_OPTION}\n",  # not lookup-first
    ):
        file.write_text(refused, encoding="utf-8")
        assert paired.run("replay", "run", *data).error_code == "E_VALIDATION"


def test_req_016_30_earlier_fit_and_fallback(
    paired: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The weights see the reserved month only, and their evidence only the months before."""
    answer = RankedPrediction(("c", "a", "b"), 0.4, 0.0, (0.4, 0.4, 0.0))
    flat = np.zeros((3, 3))
    for examples, status in (
        ([], "insufficient_examples"),
        ([(flat, 0), (flat, 0), (flat, None)], "one_outcome"),
        ([(flat, 1), (flat, 2)], "one_outcome"),
    ):
        fit = fit_rerank(examples)
        assert (fit.status, fit.weights) == (status, None)
        assert fit.rerank(answer, flat) == ("c", 0.4)
    # Nothing is similar and one probability is zero: finite features, no share.
    index = ExampleIndex([{"text": "kiwi"}], ["z"], ["text"])
    (features,) = index.features([{"text": "!!!"}], [answer])
    assert np.isfinite(features).all()
    assert features[:, 1:].tolist() == [[0.0, 0.0]] * 3
    # Equal scores keep the base order, with fewer than five categories.
    tied = np.zeros((3, 3))
    assert RerankFit((0.0, 0.0, 1.0), "fitted").rerank(answer, tied)[0] == "c"
    sure = RankedPrediction(("a", "b"), 1.0, 1.0, (1.0, 1.0))  # a mass far above 1
    assert RerankFit((1.0, 0.0, 0.0), "fitted").rerank(sure, np.zeros((2, 3))) == ("a", 0.5)
    # A mass that rounding put above 1 is clamped before it is shared out, not after.
    five = RankedPrediction(("a", "b", "c", "d", "e"), 1.0, 1.0, (1.0, 2**-52, 0.0, 0.0, 0.0))
    assert math.fsum(five.scores) == 1.0000000000000002
    assert RerankFit((1.0, 0.0, 0.0), "fitted").rerank(five, np.zeros((5, 3))) == ("a", 0.2)
    taught = np.array([[0.0, 0.0, 0.0], [0.0, 1.0, 1.0]])
    fit = fit_rerank([(taught, 1)] * 6 + [(taught[::-1], 0), (taught, None)])
    assert (fit.status, fit.top1_right, fit.top1_wrong, fit.outside) == ("fitted", 1, 6, 1)
    assert fit.weights is not None
    assert min(fit.weights[1:]) > 0

    indexed: list[set[str]] = []
    fitted: list[tuple[set[str], set[str]]] = []
    fit_window = replay.fit_rerank_window

    class Observed(ExampleIndex):
        def __init__(
            self, rows: Sequence[Mapping[str, JsonValue]], labels: Sequence[str],
            text_fields: Sequence[str],
        ) -> None:  # fmt: skip
            indexed.append({str(row["date"]) + str(row["description"]) for row in rows})
            super().__init__(rows, labels, text_fields)

    def observe(*args: Any) -> RerankFit:
        inputs = args[3]
        fitted.append((indexed[-1], {str(row["date"]) + str(row["description"]) for row in inputs}))
        return fit_window(*args)

    monkeypatch.setattr(replay, "ExampleIndex", Observed)
    monkeypatch.setattr(replay, "fit_rerank_window", observe)
    report = _replay(paired)
    assert report["failures"] == []
    assert len(fitted) == len(report["months"])
    for month, (earlier, rows), outer in zip(report["months"], fitted, indexed[1::2], strict=True):
        last = max(item[:7] for item in outer)  # outer train ends with the reserved month
        assert {item for item in outer if item[:7] == last} == rows
        # One month, the inner tune, lies between the evidence and the fit rows.
        assert max(item[:7] for item in earlier) < sorted({item[:7] for item in outer})[-2]
        assert earlier < outer
        assert last < month


def _check_score_alignment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The real head, six classes in task order and a tie between the fifth and the sixth."""
    model = load_registry().get("qwen3-embedding-0.6b")
    classes = ["f", "c", "e", "a", "d", "b"]
    config = ModelConfig(
        base_model=model.id, revision=str(model.revision), text_fields=["text"],
        classes=classes, max_length=4, batch_size=2,
    )  # fmt: skip
    logits = np.array([0, 3, 1, 2, 4, 0], dtype=np.float32)
    tensors = {"coef": logits[:, None], "intercept": np.zeros(6, dtype=np.float32)}
    save_file(tensors, tmp_path / embedding.HEAD_WEIGHTS_FILE)
    encoder = SimpleNamespace(embed=lambda *_a, **_k: np.ones((1, 1), dtype=np.float32))
    monkeypatch.setattr(embedding, "Encoder", lambda *_: encoder)
    head = embedding.EMBEDDING_HEAD.load(tmp_path, config, Weights(model, tmp_path), "cpu")
    predictor = ClassifierPredictor(ArtifactManifest.model_construct(), head)
    (answer,) = predictor.predict_ranked([{"text": "synthetic"}])
    assert answer.labels == ("d", "c", "a", "e", "f")
    chances = np.exp(logits) / np.exp(logits).sum()
    assert answer.scores == pytest.approx([chances[classes.index(name)] for name in answer.labels])
    assert answer.scores[0] == answer.confidence


def test_req_016_31_changed_ranking_routes_and_threshold(
    paired: LockedProject, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Base-routed labels change, lookup answers do not, and outer tune sets the threshold."""
    _check_score_alignment(tmp_path, monkeypatch)
    chosen: list[tuple[int, float | None]] = []
    tune_sizes: list[int] = []
    train = replay.train_steps

    def threshold(outcomes: Sequence[tuple[float, bool]], limit: str) -> float | None:
        assert all(0.0 <= score <= 1.0 for score, _ in outcomes)
        chosen.append((len(outcomes), select_threshold(outcomes, limit)))
        return chosen[-1][1]

    def spy(
        ready: Prepared, record: RunRecord, steps: Sequence[Step],
        sets: MaterializedSets, artifacts: Path,
    ) -> Any:  # fmt: skip
        tune_sizes.append(len(read_parquet(sets.dev_path, ["input_json"]).rows))
        return train(ready, record, steps, sets, artifacts)

    monkeypatch.setattr(replay_rerank, "select_threshold", threshold)
    monkeypatch.setattr(replay, "train_steps", spy)
    report = _replay(paired)
    assert report["failures"] == []
    n = len(report["months"])
    assert [size for size, _ in chosen] == tune_sizes[n + 1 :: 2]  # the outer tune rows
    rows = _rows(paired, report)
    reference = {(row["month"], row["row_id"]): row for row in rows if row["entry"] == "reference"}
    thresholds = {month: cut for month, (_, cut) in zip(report["months"], chosen, strict=True)}
    changed = 0
    for row in (row for row in rows if row["entry"] == "rerank"):
        same = reference[row["month"], row["row_id"]]
        assert row["original_label"] == same["label"]
        assert row["original_confidence"] == same["confidence"]
        if row["route"] == "lookup":
            assert (row["label"], row["confidence"]) == (same["label"], "1.0")
        else:
            assert row["label"] in ("alpha", "bravo")
            changed += row["label"] != same["label"]
        cut = thresholds[str(row["month"])]
        assert row["threshold"] == (None if cut is None else repr(cut))
        assert row["filed"] == int(cut is not None and float(str(row["confidence"])) >= cut)
    assert changed > 0


def test_req_016_32_aggregate_counts_and_resume(
    paired: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Counts show reranked and fallback windows, hold no row content and survive a resume."""
    fit_window = replay.fit_rerank_window
    calls = 0

    def first_falls_back(*args: Any) -> RerankFit:
        nonlocal calls
        calls += 1
        return RerankFit(None, "one_outcome") if calls == 1 else fit_window(*args)

    monkeypatch.setattr(replay, "fit_rerank_window", first_falls_back)
    report = _replay(paired)
    assert report["failures"] == []
    folder = _folder(paired, report) / "replay"
    text = (folder / "rerank.json").read_text(encoding="utf-8")
    assert not any(word in text for word in (*_COLOURS, *_SHAPES, "regular", "alpha", "bravo"))
    counts = json.loads(text)
    rows = _rows(paired, report)
    reference = {(row["month"], row["row_id"]): row for row in rows if row["entry"] == "reference"}
    assert [item["month"] for item in counts["windows"]] == report["months"]
    for item in counts["windows"]:
        mine = [r for r in rows if r["entry"] == "rerank" and r["month"] == item["month"]]
        model = [r for r in mine if r["route"] == "model"]
        pairs = [(r["original_correct"], r["reranked_correct"]) for r in model]
        assert item["model_rows"] == len(model) > 0
        assert item["lookup_rows"] == len(mine) - len(model) > 0
        assert item["wrong_to_right"] == pairs.count((0, 1))
        assert item["right_to_wrong"] == pairs.count((1, 0))
        assert item["top1_correct_after"] - item["top1_correct_before"] == (
            item["wrong_to_right"] - item["right_to_wrong"]
        )
        assert item["top3_correct"] == item["top5_correct"] == len(model)  # two categories
        if item["status"] == "one_outcome":
            assert item["reranked_rows"] == item["changed_labels"] == 0
            for row in mine:
                same = reference[row["month"], row["row_id"]]
                assert all(row[key] == same[key] for key in ("label", "confidence", "filed"))
        else:
            assert (item["status"], item["reranked_rows"]) == ("fitted", len(model))
    (total,) = counts["totals"]
    assert (total["windows_reranked"], total["windows_fallback"]) == (len(report["months"]) - 1, 1)
    assert total["wrong_to_right"] > total["right_to_wrong"]

    predictions = (folder / "predictions.parquet").read_bytes()
    sorted((folder / "windows").glob("e2-*.parquet"))[-1].unlink()
    assert _replay(paired, "--resume", report["run_id"]) == report
    assert (folder / "predictions.parquet").read_bytes() == predictions
    assert (folder / "rerank.json").read_text(encoding="utf-8") == text
