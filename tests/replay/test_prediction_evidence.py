"""Synthetic acceptance for opt-in prediction evidence. No GPU or model weights."""

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from subledger.api import replay, replay_dedicated_rerank, run
from subledger.api.replay_prediction_evidence import (
    CapturedReplayEvidence,
    DiagnosticRow,
    ReplayEvidenceCapture,
    WindowPredictionEvidence,
    diagnose_selection,
)
from subledger.api.replay_rerank import RerankPrediction
from subledger.backends import dedicated_rerank
from subledger.backends.confidence import RankedPrediction
from subledger.backends.local_cuda import LocalCudaBackend
from subledger.backends.prediction_evidence import PredictionEvidence
from subledger.backends.predictions import DevPrediction
from subledger.backends.rows import LabelledRow
from subledger.core import ErrorCode, JsonValue, SubledgerError
from subledger.core.errors import OpFailure
from subledger.registry.loader import load_registry
from subledger.replay import diagnostic_disclosure
from subledger.storage.parquet import read_parquet
from subledger.storage.project import Project
from subledger.storage.runs import RunStore
from tests.cli.conftest import TASK, LockedProject
from tests.replay.test_embedding_benchmark import _CHALLENGER, _REFERENCE, _hardware, _write
from tools import replay_prediction_evidence as evidence_tool


def test_req_016_70_captures_prediction_signals(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The dedicated predictor must capture the optional Classify signals during prediction."""
    train = [
        LabelledRow("a1", {"description": "a1"}, "a"),
        LabelledRow("a2", {"description": "a2"}, "a"),
        LabelledRow("b1", {"description": "b1"}, "b"),
    ]
    tune = LabelledRow("tune", {"description": "tune"}, "a")
    test = [{"description": "lookup"}, {"description": "query"}]
    ranked = RankedPrediction(("a", "b"), 0.6, 0.3, (0.6, 0.3))
    monkeypatch.setattr(
        dedicated_rerank, "_encode_window",
        lambda *_: dedicated_rerank.EncodedWindow(
            ("a1", "a2", "b1"), np.array([[0., 1.], [-1., 0.], [0.8, 0.6]]),
            [ranked, ranked], np.array([[0., 1.], [1., 0.]]),
        ),
    )  # fmt: skip
    monkeypatch.setattr(
        replay_dedicated_rerank, "lookup_first_dev",
        lambda *_: [(tune, DevPrediction("tune", "a", 0.6), False)],
    )  # fmt: skip
    monkeypatch.setattr(
        replay_dedicated_rerank, "load_decision", lambda *_: SimpleNamespace(threshold=0.9)
    )
    monkeypatch.setattr(
        replay_dedicated_rerank, "load_predictor",
        lambda *_: SimpleNamespace(predict=lambda _: [
            {"label": "a", "confidence": 1.0}, {"label": "a", "confidence": 0.0},
        ]),
    )  # fmt: skip
    scored: list[int] = []

    def log_yes(pairs: Sequence[Mapping[str, JsonValue]]) -> list[float]:
        scored.append(len(pairs))
        return [-4.0, -0.2]

    monkeypatch.setattr(
        replay_dedicated_rerank, "score_window", lambda prepare, _: prepare()(log_yes)
    )
    entry = load_registry().get("qwen3-reranker-4b")
    old = replay_dedicated_rerank.predict_dedicated_window(
        tmp_path, tmp_path / "dev", "0.01", entry, train, test, ("description",)
    )
    capture: list[WindowPredictionEvidence] = []
    result = replay_dedicated_rerank.predict_dedicated_window(
        tmp_path, tmp_path / "dev", "0.01", entry, train, test, ("description",),
        capture=capture.append,
    )  # fmt: skip
    assert result == old
    assert scored == [2, 2, 2, 2]
    (window,) = capture
    assert len(window.tune) == 1
    assert window.tune[0] is not None
    assert window.tune[0].nearest_train_similarity == 1.0
    lookup, signal = window.test
    assert lookup is None
    assert signal is not None
    assert signal.head_top_probability == 0.6
    assert signal.head_top_gap == 0.3
    assert signal.chosen_head_probability == 0.3
    assert signal.chosen_log_yes == -0.2
    assert signal.head_agrees is False
    assert signal.final_confidence == result[0][1].confidence
    assert signal.final_margin == pytest.approx(2 * result[0][1].confidence - 0.9)
    assert signal.nearest_train_similarity == 0.8
    assert signal.neighbour_agreement == pytest.approx(1 / 3)
    assert signal.train_support == 1


def test_req_016_71_captures_complete_selection_in_memory(  # noqa: PLR0915 - one replay boundary test
    months_project: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Replay must expose evidence only through the complete fresh local selection capture."""
    project = months_project
    _write(project, _REFERENCE, _CHALLENGER + "  category_rerank: qwen3_4b_fp16_v1\n")
    monkeypatch.delenv("SUBLEDGER_AGENT", raising=False)
    monkeypatch.setattr(LocalCudaBackend, "not_ready_reason", lambda _: None)
    monkeypatch.setattr(LocalCudaBackend, "unavailable_methods", lambda _: {})
    monkeypatch.setattr(run, "require_weights", lambda *_: None)
    monkeypatch.setattr(run, "detect_hardware", lambda: _hardware(12_288))
    monkeypatch.setattr(replay_dedicated_rerank, "detect_hardware", lambda: _hardware(12_288))
    monkeypatch.setattr(replay_dedicated_rerank.ModelSource, "present", lambda *_: None)
    monkeypatch.setattr(replay, "train_steps", lambda *_: None)
    monkeypatch.setattr(
        replay, "_ordinary_predictions",
        lambda _, rows: ([RerankPrediction("alpha", 0.5, None) for _ in rows], None),
    )  # fmt: skip
    emit = True
    fail_entry = False
    called: list[bool] = []

    def dedicated(
        *_args: object, capture: Callable[[WindowPredictionEvidence], None] | None = None
    ) -> tuple[list[RerankPrediction], None, list[dict[str, object]]]:
        inputs = _args[5]
        assert isinstance(inputs, list)
        size = len(inputs)
        called.append(capture is not None)
        if fail_entry and capture is None:
            raise SubledgerError(ErrorCode.E_CHECK_FAILED, "Synthetic replay failure.")
        if capture is not None and emit:
            capture(WindowPredictionEvidence(
                (None,) * 120, (PredictionEvidence(final_confidence=0.5),) * size,
            ))  # fmt: skip
        return (
            [RerankPrediction("alpha", 0.5, None)] * size,
            None,
            [{"route": "model", "threshold": None, "filed": 0}] * size,
        )

    monkeypatch.setattr(replay, "predict_dedicated_window", dedicated)
    request = replay.ReplayRunRequest(
        project=project.root, task=TASK, dataset=[project.dataset_id],
        file=project.root / "candidates.yaml", windows=3, confirm_months=1,
    )  # fmt: skip
    ordinary = replay.run_replay(request)
    assert called == [False, False, False]
    called.clear()
    capture = ReplayEvidenceCapture(2)
    measured = replay.run_replay(request, evidence=capture)
    assert called == [True, True, False]
    assert isinstance(measured.data, replay.ReplayReport)
    assert capture.result is not None
    assert tuple(month for month, _ in capture.result.windows) == measured.data.choice.choose_months
    assert all(len(window.test) == 60 for _, window in capture.result.windows)
    assert all(len(window.tune) == 120 for _, window in capture.result.windows)
    store = RunStore(Project.open(project.root))
    assert measured.run_id is not None
    assert ordinary.run_id is not None
    original = store.get(ordinary.run_id)
    captured = store.get(measured.run_id)
    assert original.config == captured.config
    path = Path("replay") / "predictions.parquet"
    assert read_parquet(original.run_dir / path) == read_parquet(captured.run_dir / path)

    with pytest.raises(SubledgerError, match="fresh"):
        replay.run_replay(
            request.model_copy(update={"resume": measured.run_id}),
            evidence=ReplayEvidenceCapture(2),
        )
    monkeypatch.setenv("SUBLEDGER_AGENT", "1")
    with pytest.raises(SubledgerError, match="owner"):
        replay.run_replay(request, evidence=ReplayEvidenceCapture(2))
    monkeypatch.delenv("SUBLEDGER_AGENT")
    emit = False
    incomplete = ReplayEvidenceCapture(2)
    with pytest.raises(OpFailure, match="incomplete") as missing:
        replay.run_replay(request, evidence=incomplete)
    assert incomplete.result is None
    assert missing.value.run_id is not None
    assert store.get(missing.value.run_id).run_id == missing.value.run_id

    emit = True
    fail_entry = True
    with pytest.raises(OpFailure, match="incomplete") as failed:
        replay.run_replay(request, evidence=ReplayEvidenceCapture(2))
    assert failed.value.run_id is not None
    assert (store.get(failed.value.run_id).run_dir / "replay" / "report.json").is_file()
    _assert_refused_candidates(request, project, monkeypatch)


def _assert_refused_candidates(
    request: replay.ReplayRunRequest, project: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> None:
    for index in (0, 1, 3):
        with pytest.raises(SubledgerError, match="position of a dedicated"):
            replay.run_replay(request, evidence=ReplayEvidenceCapture(index))
    reference, dedicated = replay._candidates(request, Project.open(project.root))
    for update in (
        {"category_intelligence": "frozen_cosine_v1"},
        {"fallback_confidence": "top_gap_logistic_v1"},
        {"category_rerank": "top5_neighbour_logit_v1"},
        {},
    ):
        comparator = replace(reference, entry=reference.entry.model_copy(update=update))
        if not update:
            comparator = replace(comparator, companion=reference.ready.models[0])
        with monkeypatch.context() as patch:
            patch.setattr(replay, "_candidates", lambda *_, found=comparator: [found, dedicated])
            with pytest.raises(SubledgerError, match="sidecars"):
                replay.run_replay(request, evidence=ReplayEvidenceCapture(2))
    backend = reference.ready.backends[reference.ready.models[0].backend]
    remote = backend.capabilities().model_copy(update={"data_leaves_machine": True})
    monkeypatch.setattr(replay, "_candidates", lambda *_: [reference, dedicated])
    monkeypatch.setattr(type(backend), "capabilities", lambda _: remote)
    with pytest.raises(SubledgerError) as refused:
        replay.run_replay(request, evidence=ReplayEvidenceCapture(2))
    assert refused.value.code == ErrorCode.E_PRIVACY_REFUSED


def test_req_016_72_limits_aggregate_disclosure(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The diagnostic must release only selection aggregates that pass disclosure checks."""
    high = PredictionEvidence(final_confidence=0.9, final_margin=0.9)
    mid = PredictionEvidence(final_confidence=0.9, final_margin=0.5)
    low = PredictionEvidence(final_confidence=0.9, final_margin=0.1)
    first = [DiagnosticRow(False, True, mid)] * 25 + [DiagnosticRow(False, False, low)] * 25
    second = [DiagnosticRow(False, True, high)] * 25 + [DiagnosticRow(False, False, high)] * 25
    safe = diagnose_selection([(first, ()), (second, ())])
    assert safe.deferred == (50, 50)
    assert safe.auc_bands["final_margin"] == (0.7, 0.5)
    assert safe.auc_bands["chosen_log_yes"] is None
    assert not safe.disclosure_limited

    sparse = [*first[:24], DiagnosticRow(False, True, low), *first[25:]]
    small = diagnose_selection([(sparse, ()), (second, ())])
    assert small.deferred == safe.deferred
    assert small.auc_bands["final_margin"] is None
    assert diagnose_selection([(first[:2] + first[25:], ())]).deferred is None
    assert diagnose_selection([([*first, DiagnosticRow(True, True, None)], ())]).deferred is None

    # The first month's right group and this report group differ by one record.
    complement = diagnose_selection([(first, (frozenset(range(26)),)), (second, ())])
    assert complement.auc_bands["final_margin"] is None

    with monkeypatch.context() as patch:
        patch.setattr(diagnostic_disclosure, "_finds", lambda _: None)
        over_limit = diagnose_selection([(first, ()), (second, ())])
    assert over_limit.disclosure_limited
    assert over_limit.deferred is None
    assert all(band is None for band in over_limit.auc_bands.values())

    def fresh(_request: replay.ReplayRunRequest, *, evidence: ReplayEvidenceCapture) -> None:
        assert evidence.entry_index == 2
        evidence.result = CapturedReplayEvidence((), safe, "0" * 64, "T1")

    monkeypatch.setattr(evidence_tool, "run_replay", fresh)
    args = [
        "--project", "synthetic", "--task", TASK, "--dataset", "synthetic",
        "--file", "candidates.yaml", "--entry-index", "2",
    ]  # fmt: skip
    assert evidence_tool.main(args) == 0
    report = json.loads(capsys.readouterr().out)
    assert report == {
        "schema_version": 1,
        "evidence": "exploratory_replay_selection",
        "isolation_tier": "T1",
        "scorer_code_hash": "0" * 64,
        "deferred": {"correct": 50, "wrong": 50},
        "discrimination_status": "available",
        "disclosure_limited": False,
        "auc_bands": {
            name: None if bands is None else {"signal": bands[0], "confidence": bands[1]}
            for name, bands in safe.auc_bands.items()
        },
    }
    monkeypatch.setattr(
        evidence_tool, "run_replay",
        lambda _request, *, evidence: setattr(
            evidence, "result", CapturedReplayEvidence((), over_limit, "0" * 64, "T1")
        ),
    )  # fmt: skip
    assert evidence_tool.main(args) == 0
    withheld = json.loads(capsys.readouterr().out)
    assert withheld["discrimination_status"] == "unavailable"
    assert withheld["disclosure_limited"] is True

    def broken(_request: replay.ReplayRunRequest, *, evidence: ReplayEvidenceCapture) -> None:
        assert evidence.result is None
        error = SubledgerError(ErrorCode.E_VALIDATION, "Synthetic content to withhold.")
        raise OpFailure([error.to_item()], run_id="run_0123456789abcdef")

    monkeypatch.setattr(evidence_tool, "run_replay", broken)
    assert evidence_tool.main(args) == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err.splitlines() == [
        "E_VALIDATION: The replay evidence is incomplete.",
        "Local replay run run_0123456789abcdef",
    ]
