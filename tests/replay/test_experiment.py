"""Synthetic acceptance for the four replay arms. No encoder weights are downloaded."""

import json
from collections import Counter
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest
from numpy.typing import NDArray
from pydantic import ValidationError

from subledger.api import replay, replay_experiment, run
from subledger.api.batch import RunEntry
from subledger.api.models import RunStartRequest
from subledger.api.run import Prepared, Step
from subledger.backends.base import BackendProtocol, JobHandle, JobSpec
from subledger.backends.category_evidence import CategoryEvidence
from subledger.backends.confidence import RankedPrediction
from subledger.backends.local_cpu import LocalCpuBackend, jobfiles, worker
from subledger.core.ids import canonical_json, sha256_bytes
from subledger.data.models import MaterializedSets
from subledger.jobs.runner import InlineRunner
from subledger.jobs.service import SubmitRequest, submit_job, wait_job
from subledger.replay.confidence import rolling_splits
from subledger.replay.experiment import PredictionPair, compare_experiment
from subledger.replay.windows import Window
from subledger.scoring.models import DevMetrics
from subledger.storage.project import Project
from subledger.storage.runs import RunRecord
from subledger.taskspec.models import TaskSpec
from tests.cli.conftest import TASK, LockedProject
from tests.replay.test_rerank import _folder, _RankedBase, _rows
from tests.replay.test_rerank import paired as paired_fixture
from tests.replay.test_run import _replay

_CATEGORY = {"category_intelligence": "frozen_cosine_v1"}
_POOLED = {"rerank_history": "rolling_logit_v1"}
_BASE = {
    "rung": "embedding_head",
    "lookup_first": True,
    "seed": 1337,
    "params": {"head": "logreg", "c_milli": 100000},
}
paired = paired_fixture


def test_req_016_39_replay_recipe_identity(
    paired: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> None:
    entries = [
        RunEntry.model_validate(_BASE | mode)
        for mode in ({}, _CATEGORY, _POOLED, _CATEGORY | _POOLED)
    ]
    settings = [replay.settings_hash(replay._entry_config(entry)) for entry in entries]
    legacy = entries[0].model_dump(
        exclude={
            "name",
            "seed",
            "category_intelligence",
            "category_definitions",
            "rerank_history",
            "fallback_confidence",
            "category_rerank",
            "rerank_confidence",
            "agreement",
            "companion",
        }
    )
    assert settings[0] == sha256_bytes(canonical_json(legacy))
    assert len(set(settings)) == 4
    defined = RunEntry.model_validate(_BASE | _CATEGORY | {"category_definitions": {"alpha": "A"}})
    assert replay.settings_hash(replay._entry_config(defined)) not in settings
    with pytest.raises(ValidationError):
        RunEntry.model_validate(_BASE | _CATEGORY | {"category_rerank": "top5_neighbour_logit_v1"})
    with pytest.raises(ValidationError):
        RunEntry.model_validate(_BASE | {"category_definitions": {"a": "definition"}})

    file = paired.root / "candidates.yaml"
    for option in (*_CATEGORY, *_POOLED, "category_definitions"):
        file.write_text(json.dumps({"runs": [_BASE | {option: None}]}), encoding="utf-8")
        result = paired.run(
            "run", "batch", "--task", TASK, "--dataset", paired.dataset_id, "--file", str(file)
        )
        assert result.error_code == "E_VALIDATION"
    prepare = replay.prepare_run

    def prepared_qwen(request: RunStartRequest) -> Prepared:
        ready = prepare(request)
        model = replace(ready.models[0], base_model="qwen3-embedding-0.6b")
        return replace(ready, steps=(*ready.steps[:-1], model))

    monkeypatch.setattr(replay, "prepare_run", prepared_qwen)
    for bad, error_text in (
        (
            _BASE | _CATEGORY | {"category_definitions": {"unconfigured": "definition"}},
            "Category definitions must name configured labels.",
        ),
        (_BASE | _POOLED | {"lookup_first": False}, "needs a local lookup-first"),
    ):
        file.write_text(json.dumps({"runs": [bad]}), encoding="utf-8")
        result = paired.run(
            "replay", "run", "--task", TASK, "--dataset", paired.dataset_id, "--file", str(file)
        )
        assert result.error_code == "E_VALIDATION"
        assert error_text in result.stdout


def test_req_016_40_semantic_evidence_uses_config_and_prefix() -> None:
    calls: list[list[str]] = []

    def encode(texts: Sequence[str]) -> NDArray[np.float64]:
        calls.append(list(texts))
        return np.array([[0.0, 1.0] if "travel" in text else [1.0, 0.0] for text in texts])

    index = CategoryEvidence(
        ("ordinary", "travel"),
        {"travel": "travel fares"},
        ["text"],
        [{"text": "old purchase"}],
        ["ordinary"],
    )
    base = RankedPrediction(("ordinary",), 0.8, 0.8, (0.8,))
    (ranked,) = index.rank(
        [{"text": "travel request", "category": "future-marker"}], [base], encode
    )
    assert ranked.labels == ("travel", "ordinary")
    assert ranked.confidence > 0.49
    assert [text for batch in calls for text in batch] == [
        "ordinary",
        "travel\ntravel fares",
        "old purchase",
        "travel request",
    ]
    cold = CategoryEvidence(("other", "ordinary"), {}, ["text"], [], [])
    warm = CategoryEvidence(
        ("other", "ordinary"), {}, ["text"], [{"text": "travel reviewed"}], ["ordinary"]
    )
    tied = RankedPrediction(("other", "ordinary"), 0.5, 0.0, (0.5, 0.5))
    query = [{"text": "travel request"}]
    assert cold.rank(query, [tied], encode)[0].labels[0] == "other"
    assert warm.rank(query, [tied], encode)[0].labels[0] == "ordinary"


def _check_rolling_splits() -> None:
    # Missing March makes April ineligible for fitting.
    splits = rolling_splits(
        [
            ("a", "2022-01-02", "a"),
            ("b", "2022-01-03", "b"),
            ("c", "2022-02-01", "c"),
            ("d", "2022-04-01", "d"),
            ("e", "2022-05-01", "e"),
            ("f", "2022-06-01", "f"),
        ]
    )
    assert [(s.tune_ids, s.fit_ids) for s in splits] == [(("d",), ("e",)), (("e",), ("f",))]
    assert splits[0].train_ids == ("a", "b", "c")
    assert splits[1].train_ids == ("a", "b", "c", "d")


def _inline_cpu_jobs(monkeypatch: pytest.MonkeyPatch, root: Path) -> None:
    """Build the real artifacts while avoiding two subprocesses per synthetic fit."""

    def start(_backend: LocalCpuBackend, _handle: JobHandle, directory: Path, job: JobSpec) -> None:
        jobfiles.write_done(directory, worker._train(root, job, directory))

    def inline(project: Project, job: JobSpec, spec: TaskSpec, backend: BackendProtocol) -> str:
        request = SubmitRequest(run_id=job.run_id, job_spec=job)
        result = submit_job(project, request, spec, backend, InlineRunner(backend))
        assert result.job_id is not None
        wait_job(project, result.job_id, timeout_s=1)
        return result.job_id

    monkeypatch.setattr(LocalCpuBackend, "_start", start)
    monkeypatch.setattr(run, "run_job", inline)


def _check_routes(rows: Sequence[dict[str, object]], names: Sequence[str]) -> None:
    keys = {
        name: Counter((r["month"], r["row_id"]) for r in rows if r["entry"] == name)
        for name in names
    }
    assert all(key == keys["reference"] for key in keys.values())
    reference = {(row["month"], row["row_id"]): row for row in rows if row["entry"] == "reference"}
    for row in rows:
        if row["route"] == "lookup":
            assert row["label"] == reference[row["month"], row["row_id"]]["label"]
            assert row["confidence"] == "1.0"
        if row["route"] is not None:
            threshold = row["threshold"]
            assert row["filed"] == int(
                threshold is not None and float(str(row["confidence"])) >= float(str(threshold))
            )


def stand_in_backends(monkeypatch: pytest.MonkeyPatch, root: Path) -> None:
    """Run the real replay on CPU stand-ins for the frozen encoder and its head."""
    _inline_cpu_jobs(monkeypatch, root)

    def prepare(request: RunStartRequest) -> Prepared:
        assert request.seed == 1337
        assert set(request.param) == {"head=logreg", "c_milli=100000"}
        ready = cpu_prepare(request.model_copy(update={"param": []}))
        model = replace(
            ready.models[0],
            base_model="qwen3-embedding-0.6b",
            params={"head": "logreg", "c_milli": 100000},
        )
        return replace(ready, steps=(*ready.steps[:-1], model))

    def train(
        ready: Prepared,
        record: RunRecord,
        steps: Sequence[Step],
        sets: MaterializedSets,
        artifacts: Path,
    ) -> tuple[list[DevMetrics], str | None]:
        cpu_steps = [
            replace(step, base_model="tfidf_logreg", params={})
            if step.method == "embedding_head"
            else step
            for step in steps
        ]
        return cpu_train(ready, record, cpu_steps, sets, artifacts)

    def load(path: Path) -> _RankedBase:
        return _RankedBase(replay.load_predictor(path))

    def encode(_predictor: _RankedBase, texts: Sequence[str]) -> NDArray[np.float64]:
        return np.array([[1.0, 0.0] if "circle" in text else [0.0, 1.0] for text in texts])

    cpu_prepare = replay.prepare_run
    cpu_train = replay.train_steps
    monkeypatch.setattr(replay, "prepare_run", prepare)
    monkeypatch.setattr(replay, "train_steps", train)
    monkeypatch.setattr(replay_experiment, "load_ranked_predictor", load)
    monkeypatch.setattr(_RankedBase, "encode_texts", encode, raising=False)


def write_arms(root: Path, names: Sequence[str]) -> Path:
    """A candidate file of the named arms of SPEC-016 section 1.11."""
    options = {
        "reference": {},
        "category": _CATEGORY,
        "pooled": _POOLED,
        "combined": _CATEGORY | _POOLED,
    }
    file = root / "candidates.yaml"
    runs = [_BASE | options[name] | {"name": name} for name in names]
    file.write_text(json.dumps({"runs": runs}), encoding="utf-8")
    return file


def test_req_016_41_four_arms_eight_windows(
    paired: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> None:
    _check_rolling_splits()
    stand_in_backends(monkeypatch, paired.root)

    calls: list[int] = []
    fit_sizes: list[int] = []
    choose = replay_experiment.select_threshold
    rerank = replay.fit_rerank

    def select(outcomes: Sequence[tuple[float, bool]], limit: str) -> float | None:
        calls.append(len(outcomes))
        return choose(outcomes, limit)

    def fit(examples: Sequence[replay.RerankExample]) -> replay.RerankFit:
        fit_sizes.append(len(examples))
        return rerank(examples)

    monkeypatch.setattr(replay_experiment, "select_threshold", select)
    monkeypatch.setattr(replay, "fit_rerank", fit)
    names = ("reference", "category", "pooled", "combined")
    write_arms(paired.root, names)
    report = _replay(paired, "--windows", "8", "--min-test", "1")
    assert report["failures"] == []
    assert len(report["months"]) == 8
    assert calls == [120] * 24  # every two-month outer tuning row, for each opt-in
    assert max(fit_sizes) > 60  # a single inner month has at most 60 rows
    _check_routes(_rows(paired, report), names)
    folder = _folder(paired, report) / "replay"
    aggregate = (folder / "experiment.json").read_bytes()
    assert len(json.loads(aggregate)["comparisons"]) == 3
    sorted((folder / "windows").glob("e4-*.parquet"))[-1].unlink()
    assert (
        _replay(paired, "--windows", "8", "--min-test", "1", "--resume", report["run_id"]) == report
    )
    assert (folder / "experiment.json").read_bytes() == aggregate


def _check_experiment_sidecars(folder: Path) -> None:
    experiment = replay._Candidate(2, "experiment", RunEntry.model_validate(_POOLED), Mock(), "exp")
    legacy_rank = replay._Candidate(
        3, "legacy-rank", RunEntry(category_rerank="top5_neighbour_logit_v1"), Mock(), "rank"
    )
    legacy_confidence = replay._Candidate(
        4, "legacy-trust", RunEntry(fallback_confidence="top_gap_logistic_v1"), Mock(), "trust"
    )
    row: dict[str, object] = {
        "entry": "experiment",
        "seed": 1337,
        "month": "2022-04",
        "row_id": "synthetic",
        "route": "model",
        "label": "unseen",
        "original_label": "ordinary",
        "original_correct": 0,
        "reranked_correct": 1,
        "top3_correct": 1,
        "top5_correct": 1,
        "rerank_status": "fitted",
        "rerank_top1_right": 5,
        "rerank_top1_wrong": 5,
        "rerank_outside": 0,
    }
    rank = row | {"entry": "legacy-rank"}
    confidence = {
        "entry": "legacy-trust",
        "seed": 1337,
        "month": "2022-04",
        "row_id": "synthetic",
        "route": "model",
        "fit_status": "fitted",
        "fit_correct": 5,
        "fit_incorrect": 5,
        "top3_correct": 1,
        "top5_correct": 1,
    }
    legacy = [legacy_rank, legacy_confidence]
    rank_file, confidence_file = folder / "rerank.json", folder / "confidence.json"
    replay._write_predictions(folder, legacy, [rank, confidence])
    expected = (rank_file.read_bytes(), confidence_file.read_bytes())
    replay._write_predictions(folder, [experiment, *legacy], [row, rank, confidence])
    assert (rank_file.read_bytes(), confidence_file.read_bytes()) == expected
    # A resume of an experiment-only run must leave no previously generated legacy sidecar.
    replay._write_predictions(folder, [experiment], [row])
    assert not rank_file.exists()
    assert not confidence_file.exists()
    stale = (rank_file, confidence_file, folder / "experiment.json")
    for path in stale:
        path.write_text('{"corrected": 6}', encoding="utf-8")
    replay._clear_experiment_aggregates(folder)
    assert not any(path.exists() for path in stale)


def _check_suppressed_complement() -> None:
    ids = tuple(f"synthetic-complement-{i}" for i in range(30))
    windows = [Window(month="2022-04", train_ids=("past",), tune_ids=(), test_ids=ids)]
    labels = dict.fromkeys((*ids, "past"), "ordinary")
    original = [
        {"month": "2022-04", "row_id": row_id, "label": "ordinary" if i < 15 else "other"}
        for i, row_id in enumerate(ids)
    ]
    # Six corrections and one regression. Known aggregate margins of 15 and 20
    # reveal the small regression if the six corrections or their confusion cell escapes.
    variant = [
        pred | {"label": "ordinary" if i >= 15 else "other"} if 14 <= i < 21 else pred
        for i, pred in enumerate(original)
    ]
    (arm,) = compare_experiment(
        windows, labels, ("ordinary", "other"), {2: PredictionPair(original, variant)}
    )["comparisons"]
    assert arm["corrected"] is arm["regressed"] is None
    assert arm["unseen_corrected"] is arm["unseen_regressed"] is None
    assert arm["removed_confusions"] == arm["introduced_confusions"] == []


def _check_monthly_complements() -> None:
    windows: list[Window] = []
    labels = {"past": "ordinary"}
    before: list[dict[str, object]] = []
    after: list[dict[str, object]] = []
    for month, right_after in (("2022-04", 11), ("2022-05", 15), ("2022-06", 5)):
        ids = tuple(f"synthetic-{month}-{i}" for i in range(20))
        windows.append(Window(month=month, train_ids=("past",), tune_ids=(), test_ids=ids))
        labels.update(dict.fromkeys(ids, "ordinary"))
        for i, row_id in enumerate(ids):
            row = {"month": month, "row_id": row_id, "seed": 1337}
            before.append(row | {"label": "ordinary" if i < 10 else "other"})
            after.append(row | {"label": "ordinary" if i < right_after else "other"})

    # Exact monthly correct-count changes are +1, +5, -5. Releasing six pooled
    # corrections and five pooled regressions exposes the singleton in April.
    (arm,) = compare_experiment(
        windows, labels, ("ordinary", "other"), {2: PredictionPair(before, after)}
    )["comparisons"]
    assert arm["corrected"] is arm["regressed"] is None
    assert arm["unseen_corrected"] is arm["unseen_regressed"] is None
    assert arm["removed_confusions"] == arm["introduced_confusions"] == []


def test_req_016_42_pooled_confusions_and_unseen(tmp_path: Path) -> None:
    ids = tuple(f"synthetic-{i}" for i in range(24))
    windows = [Window(month="2022-04", train_ids=("past",), tune_ids=(), test_ids=ids)]
    labels = {"past": "ordinary"} | {
        row_id: "unseen" if i < 6 else "ordinary" for i, row_id in enumerate(ids)
    }
    base = [{"month": "2022-04", "row_id": row_id, "label": "ordinary"} for row_id in ids]
    variant = [row | {"label": "unseen"} if i < 12 else row for i, row in enumerate(base)]
    result = compare_experiment(
        windows, labels, ("ordinary", "unseen"), {2: PredictionPair(base, variant)}
    )
    assert result["unseen_rows"] == 6
    assert result["unseen_categories"] == 1
    (arm,) = result["comparisons"]
    assert arm["corrected"] == arm["regressed"] == 6
    assert (arm["unseen_corrected"], arm["unseen_regressed"]) == (6, 0)
    assert arm["removed_confusions"] == [{"truth": 1, "prediction": 0, "count": 6}]
    assert arm["introduced_confusions"] == [{"truth": 0, "prediction": 1, "count": 6}]
    assert not any(text in json.dumps(result) for text in ("ordinary", "synthetic-", '"unseen"'))
    tight = compare_experiment(
        windows,
        labels,
        ("ordinary", "unseen"),
        {2: PredictionPair(base, [variant[0], *base[1:]]), 3: PredictionPair(base, variant[:-1])},
    )
    (arm,) = tight["comparisons"]
    assert arm["corrected"] is None
    assert arm["removed_confusions"] == []
    _check_experiment_sidecars(tmp_path)
    _check_suppressed_complement()
    _check_monthly_complements()
