"""Synthetic fixtures for the historical-label replay diagnostics."""

import json

from subledger.replay.diagnostic_labels import analyze_windows
from subledger.replay.diagnostic_types import DiagnosticInputs, EvaluationRow, HistoryRow


def _history(
    row_id: str, text: str, category: int, day: str, *, key: str = "private-payee"
) -> HistoryRow:
    return HistoryRow(
        row_id=row_id,
        text=text,
        category=category,
        context={"day": day},
        key=key,
        merchant="private merchant",
    )


def _evaluation(row_id: str, text: str, *, key: str, reference: int = 1) -> EvaluationRow:
    return EvaluationRow(
        row_id=row_id,
        text=text,
        reference=reference,
        original=0,
        reranked=reference,
        model_routed=True,
        original_score=0.5,
        reranked_score=0.5,
        key=key,
        merchant="private merchant",
    )


def test_req_016_34_historical_labels_and_training_support() -> None:
    """Label and sufficiency diagnostics pool historical evidence before suppression."""
    early = DiagnosticInputs(
        history=(
            _history("history-a", "Private   description", 0, "2025-01-01"),
            _history("history-b", "private description", 0, "2025-01-02"),
            _history("history-c", "private description", 1, "2025-03-01"),
            _history("history-d", "private description", 1, "2025-03-02"),
            _history("history-e", "private second", 1, "2025-03-05", key="private-other"),
        ),
        evaluation=(
            _evaluation("test-conflict-a", " PRIVATE description ", key="private-payee"),
            _evaluation("test-second", "private second", key="private-other"),
            _evaluation("test-future-a", "private future", key="private-future"),
        ),
    )
    late = DiagnosticInputs(
        history=(
            *early.history,
            _history("history-f", "private future", 2, "2025-04-01", key="private-future"),
            _history("history-g", "private future", 2, "2025-04-02", key="private-future"),
        ),
        evaluation=(
            _evaluation("test-conflict-b", "private description", key="private-payee"),
            _evaluation("test-second-b", "private second", key="private-other"),
            _evaluation("test-future-b", "private future", key="private-future", reference=2),
        ),
    )

    section = analyze_windows((early, late), min_group=2)
    conflict_rows = frozenset({"test-conflict-a", "test-conflict-b"})
    for key in ("description_conflict", "merchant_conflict", "description_drift", "merchant_drift"):
        assert section.masks[key] == conflict_rows
    assert section.masks["description_reference_unseen"] == frozenset()
    assert section.masks["merchant_reference_unseen"] == frozenset()

    good_pair = {"n": 2, "original_correct": 0, "reranked_correct": 2}
    assert section.aggregates["signals"] == dict.fromkeys(
        (
            "description_conflict",
            "merchant_conflict",
            "description_drift",
            "merchant_drift",
        ),
        good_pair,
    )
    assert section.aggregates["description_frequency"] == {"1": good_pair}
    assert section.aggregates["merchant_frequency"] == {"1": good_pair}
    assert section.aggregates["category_frequency"] == {
        "2-4": {"n": 6, "original_correct": 0, "reranked_correct": 6}
    }
    assert section.aggregates["training_volume"] == {
        "1-99": {"n": 6, "original_correct": 0, "reranked_correct": 6}
    }
    published = json.dumps(section.aggregates)
    for token in ("private", "2025", "history-", "test-"):
        assert token not in published

    unusual = _evaluation("test-unseen-label", "private second", key="private-other", reference=2)
    mixed = analyze_windows(
        (DiagnosticInputs(history=early.history, evaluation=(*early.evaluation, unusual)),),
        min_group=2,
    )
    for family in ("description", "merchant"):
        assert mixed.masks[f"{family}_reference_unseen"] == frozenset({unusual.row_id})
        assert mixed.masks[f"{family}_conflict"] == frozenset({"test-conflict-a"})
    assert mixed.aggregates["signals"] == {}

    sparse = analyze_windows(
        (
            DiagnosticInputs(
                history=(
                    _history("history-one", "private description", 0, "2025-01-01"),
                    _history("history-two", "private description", 1, "2025-02-01"),
                    _history("history-three", "private description", 1, "2025-02-02"),
                ),
                evaluation=early.evaluation,
            ),
        ),
        min_group=2,
    )
    assert sparse.masks["description_conflict"] == frozenset({"test-conflict-a"})
    assert sparse.masks["description_drift"] == frozenset()
