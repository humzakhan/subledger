"""Synthetic acceptance tests for aggregate replay diagnostics."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from subledger.api import replay
from subledger.replay.diagnostic_filing import coverage
from subledger.replay.diagnostic_merchant import merchant_diagnostics
from subledger.replay.diagnostic_types import DiagnosticInputs, EvaluationRow, HistoryRow
from subledger.replay.diagnostics import confusion, overlap, rerank_summary
from subledger.replay.errors import ReplayError
from subledger.storage.parquet import parquet_bytes, read_parquet
from subledger.storage.project import Project
from tests.cli.conftest import LockedProject
from tests.replay.test_rerank import paired  # noqa: F401 - reuse the synthetic project fixture
from tests.replay.test_run import _replay
from tools.replay_diagnostics import _aggregate, aligned_window, main


def test_req_016_33_replay_alignment_and_redaction(
    paired: LockedProject,  # noqa: F811 - pytest fixture
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    """Both arms must have exactly the expected visible test rows."""
    reference = {"private-id": HistoryRow("private-id", "private-description", 1)}
    original = {"private-id": {"label": "private-label", "confidence": "0.7", "filed": 1}}
    rerank = {
        "private-id": {
            "original_label": "private-label",
            "original_confidence": "0.7",
            "label": "private-label",
            "confidence": "0.7",
            "filed": 1,
            "route": "model",
            "original_correct": 1,
            "reranked_correct": 1,
            "top5_correct": 1,
            "rerank_status": "fitted",
        }
    }
    categories = {"private-label": 1}
    rows = aligned_window(reference, original, rerank, categories)
    report = json.dumps(coverage((DiagnosticInputs((), rows),), min_group=1))
    for secret in ("private-id", "private-description", "private-label"):
        assert secret not in report
    with pytest.raises(ReplayError):
        aligned_window(reference, original, {**rerank, "unexpected": {}}, categories)
    with pytest.raises(ReplayError):
        aligned_window(reference, original, rerank, {"private-label": 0})

    def saved_window(  # noqa: PLR0913, PLR0917 - matches the replay writer's signature
        project: Project,
        record: object,
        selection: object,
        rows: dict[str, replay._Row],
        candidate: replay._Candidate,
        window: replay.Window,
    ) -> list[dict[str, object]]:
        """Make the real replay writer persist stand-in answers without fitting anything."""
        del project, record, selection
        history = {rows[key].key for key in window.train_ids} - {""}
        results = []
        for key in window.test_ids:
            truth = rows[key].truth
            result = {
                "row_id": key,
                "entry": candidate.name,
                "month": window.month,
                "seed": candidate.entry.seed,
                "label": truth,
                "confidence": "0.75",
                "filed": 1,
                "is_repeat": int(rows[key].key in history),
            }
            if candidate.reranks:
                result |= {
                    "route": "model",
                    "threshold": "0.6",
                    "rerank_status": "fitted",
                    "rerank_top1_right": 5,
                    "rerank_top1_wrong": 5,
                    "rerank_outside": 0,
                    "original_label": truth,
                    "original_confidence": "0.75",
                    "original_correct": 1,
                    "reranked_correct": 1,
                    "top3_correct": 1,
                    "top5_correct": 1,
                }
            results.append(result)
        return results

    monkeypatch.setattr(replay, "_run_window", saved_window)
    report = _replay(paired)
    run = report["run_id"]
    args = [
        "--project",
        str(paired.root),
        "--run",
        run,
        "--original",
        "reference",
        "--reranked",
        "rerank",
        "--seed",
        "1337",
    ]

    def protected_access(*args: object) -> None:
        pytest.fail("The diagnostics accessed the protected store.")

    monkeypatch.setattr(Project, "protected", protected_access)
    monkeypatch.setattr("subledger.storage.project.ProtectedStore.open", protected_access)
    exit_code = main(args)
    completed = capfd.readouterr()
    assert exit_code == 0, completed.err
    output = json.loads(completed.out)
    assert output["evaluation_rows"] > 0
    assert output["isolation_tier"] == output["scorer_code_hash"] == "unknown"
    assert completed.err == ""
    for secret in (
        "row_id",
        "alpha",
        "bravo",
        "regular ",
        "reference_unseen_row_ids",
        str(paired.root),
    ):
        assert secret not in completed.out

    path: Path = paired.root / "runs" / run / "replay" / "predictions.parquet"
    table = read_parquet(path)
    path.write_bytes(parquet_bytes(replay._COLUMNS | replay.RERANK_COLUMNS, table.rows[1:]))
    assert main(args) == 2
    refused = capfd.readouterr()
    assert refused.out == ""
    assert "visible window membership" in refused.err


def test_req_016_36_merchant_support_and_replacements() -> None:
    """Support and candidate replacements use the matching earlier window only."""
    history = (
        HistoryRow("h1", "Beacon Bakery #1", 1),
        HistoryRow("h2", "Beacon Bakery #2", 1),
        HistoryRow("h3", "Coastal Hardware", 0),
        HistoryRow("h4", "Union Store #3", 0),
        HistoryRow("h5", "Union Store #4", 1),
    )
    test = (
        EvaluationRow("a", "Beacon Bakery #5", 1, 0, 1, True),
        EvaluationRow("b", "Beacon Bakery #6", 1, 0, 1, True),
        EvaluationRow("c", "Coastal Hardwar", 1, 1, 0, True),
        EvaluationRow("d", "Coastal Hardwar", 1, 1, 0, True),
        EvaluationRow("e", "Union Store #7", 1, 0, 0, True),
        EvaluationRow("f", "Union Store #8", 1, 0, 0, True),
    )
    result = merchant_diagnostics((DiagnosticInputs(history, test),), min_group=2)
    assert result.masks["normalized_rescue_original"] == {"a", "b"}
    assert result.masks["fuzzy_regression_original"] == {"c", "d"}
    assert result.aggregates["normalized"] == {
        "supported": 4,
        "collisions": 4,
        "ambiguous": 2,
        "proposed": 2,
        "correct": 2,
        "wrong": 0,
        "rescues_original": 2,
        "regressions_original": 0,
        "rescues_reranked": 0,
        "regressions_reranked": 0,
    }


def test_req_016_37_anonymous_confusions_and_overlaps() -> None:
    """Tiny confusion cells and intersections are suppressed."""
    rows = tuple(
        EvaluationRow(str(i), "synthetic", 1, 0 if i < 5 else 1, 1, True) for i in range(8)
    )
    assert confusion(rows, min_group=2)["original"]["errors"] == 5
    masks = {
        "rescue_a": frozenset({"0", "1", "2"}),
        "rescue_b": frozenset({"0", "1", "3"}),
    }
    result = overlap(frozenset(str(i) for i in range(8)), masks, min_group=2)
    assert result["intersections"]["rescue_a"]["rescue_b"] is None
    assert '"0"' not in json.dumps(result)
    flags = [(1, 1)] * 20 + [(1, 0)] * 10 + [(0, 1)] + [(0, 0)] * 69
    paired_rows = tuple(
        EvaluationRow(str(i), "", 0, before, after, True, shortlist_hit=i != 0)
        for i, (before, after) in enumerate(flags)
    )
    summary, transitions = rerank_summary(paired_rows, min_group=5)
    assert summary["original_wrong"] == 30
    assert summary["original_wrong_shortlist_reachable"] is None
    assert summary["rescues_per_reachable_original_wrong"] is None
    assert summary["rescues"] is summary["regressions"] is None
    assert not transitions

    # A model-only count of ten errors and the pooled count of eleven reveal
    # the outcome of the sole lookup row. Merchant support can expose its count.
    routed = tuple(
        EvaluationRow(
            str(i),
            "synthetic",
            0,
            int(i < 11),
            int(i < 11),
            i != 0,
            0.75,
            0.75,
            original_filed=True,
            reranked_filed=True,
        )
        for i in range(50)
    )
    past = (HistoryRow("historical", "synthetic", 0),)
    aggregates = _aggregate((DiagnosticInputs(past, routed),), minimum=5)
    assert aggregates["evaluation_rows"] == 50
    assert aggregates["confusion_model_routed"] is None
    assert aggregates["merchant"] is None
    assert aggregates["potential_fix_overlap_model_routed"] is None
    assert aggregates["merchant_pooled"]["exact"]["rescues_original"] == 11
    pooled_signals = aggregates["potential_fix_overlap_pooled"]["signal_counts"]
    assert pooled_signals["exact_rescue_original"] == 11
    assert "rerank_rescue_original" not in pooled_signals
    assert aggregates["rerank"] is None
    assert aggregates["filing_all"]["original"]["recorded"]["n_errors"] == 11

    # Ten original errors and eleven reranked errors imply a single regression
    # when no wrong top-one answer was reachable. Removing the transition count
    # alone would still reveal it through the other sections.
    changed = tuple(
        EvaluationRow(
            str(i),
            "synthetic",
            0,
            int(i < 10),
            int(i < 11),
            True,
            0.75,
            0.75,
            original_filed=True,
            reranked_filed=True,
            shortlist_hit=i >= 10,
        )
        for i in range(50)
    )
    hidden = _aggregate((DiagnosticInputs((), changed),), minimum=5)
    assert hidden["confusion_model_routed"]["original"]["errors"] == 10
    assert hidden["filing_all"]["original"]["recorded"]["n_errors"] == 10
    assert "reranked" not in json.dumps(hidden)

    # The observed rescues would disclose a lone remaining original error
    # if their count could be subtracted from the confusion margin.
    model_only = tuple(
        replace(row, text="unseen" if i >= 9 else "synthetic", reranked=row.original)
        for i, row in enumerate(changed)
    )
    guarded = _aggregate((DiagnosticInputs(past, model_only),), minimum=5)
    assert guarded["confusion_model_routed"]["original"]["errors"] == 10
    assert guarded["merchant"]["exact"]["rescues_original"] is None
    guarded_signals = guarded["potential_fix_overlap_model_routed"]["signal_counts"]
    assert guarded_signals["exact_rescue_original"] is None


def test_req_016_38_filing_ties_and_uncertainty() -> None:
    """Equal scores enter as a block and the saved decisions remain distinct."""
    rows = tuple(
        EvaluationRow(
            str(i),
            "",
            0,
            int(i >= 4),
            0,
            True,
            0.9 if i < 4 else 0.4,
            0.7,
            original_filed=i < 2,
            reranked_filed=True,
        )
        for i in range(8)
    )
    result = coverage((DiagnosticInputs((), rows),), min_group=2)
    original = result["original"]
    assert original["recorded"]["n_filed"] == 2
    assert [point["n_filed"] for point in original["curve"]] == [4, 8]
    assert original["curve"][0]["accuracy"] == 1
    assert original["curve"][0]["wilson_95"][0] < 1
    assert result["tuning_scores"] == "unavailable"

    # The first five windows each have 20 scores, with 12 high, 4 medium, 4 low.
    # Scores at and above 0.5 are all right on selection. Confirmation adds one
    # wrong filing at the 0.5 cut. Publishing both nested cuts would reveal it.
    early = [(0.9, True)] * 12 + [(0.5, True)] * 4 + [(0.1, False)] * 4
    late = [[(0.9, True)] * 16 + [(0.1, False)] * 3] * 2 + [
        [(0.9, True)] * 17 + [(0.5, False)] + [(0.1, True)] * 5
    ]
    windows = tuple(
        DiagnosticInputs(
            (),
            tuple(
                EvaluationRow(f"{i}/{j}", "", 0, int(not right), 0, True, score, 0.8)
                for j, (score, right) in enumerate(scores)
            ),
        )
        for i, scores in enumerate([early] * 5 + late)
    )
    targets = coverage(windows, min_group=5)["original"]["targets"]
    first = targets["coverage_targets"][0]
    assert first["selection"]["n_filed"] == 60
    assert first["confirmation"]["n_filed"] == 49
    assert targets["coverage_targets"][2]["status"] == "suppressed"
    assert targets["accuracy_targets"][0]["status"] == "suppressed"

    # An individual row between a recorded filing set and a retrospective
    # filing set is still a small group, even when both original counts are large.
    recorded_rows = tuple(
        EvaluationRow(
            str(i),
            "",
            0,
            i % 2,
            i % 2,
            True,
            0.9 if i < 40 else 0.5,
            0.9 if i < 40 else 0.5,
            original_filed=i < 41,
            reranked_filed=i < 41,
        )
        for i in range(81)
    )
    compared = coverage((DiagnosticInputs((), recorded_rows),), min_group=5)
    assert compared["original"]["recorded"]["n_filed"] == 41
    assert all(point["n_filed"] != 40 for point in compared["original"]["curve"])

    # Across both arms, the second cut adds just one confirmation row.
    cross_arm = tuple(
        replace(
            window,
            evaluation=tuple(
                replace(
                    row,
                    reranked=row.original,
                    reranked_score=(0.9 if row.row_id == "7/17" else row.original_score),
                )
                for row in window.evaluation
            ),
        )
        for window in windows
    )
    compared = coverage(cross_arm, min_group=5)
    original_target = compared["original"]["targets"]["coverage_targets"][0]
    reranked_target = compared["reranked"]["targets"]["coverage_targets"][0]
    assert original_target["confirmation"]["n_filed"] == 49
    assert reranked_target["status"] == "suppressed"
