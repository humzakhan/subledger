from subledger.replay import Counts, RowRecord, count_rows, pooled_counts


def test_req_016_06_counts_match_predictions() -> None:
    # month, seed, truth, label, filed, is_repeat
    stored = [
        ("2025-01", 1, "a", "a", True, True),
        ("2025-01", 1, "a", "b", True, False),
        ("2025-01", 1, "b", "b", False, False),
        ("2025-01", 2, "a", "b", False, True),
        ("2025-02", 1, "b", "b", True, True),
    ]
    keys = ("month", "seed", "truth", "label", "filed", "is_repeat")
    records = [
        RowRecord.model_validate(dict(zip(keys, row, strict=True), confidence=0.5, row_id="x"))
        for row in stored
    ]

    windows = count_rows(records)

    assert [(w.month, w.seed) for w in windows] == [("2025-01", 1), ("2025-01", 2), ("2025-02", 1)]
    first = windows[0]
    assert (first.n_rows, first.n_filed, first.filed_errors, first.n_correct) == (3, 2, 1, 2)
    assert first.repeat == Counts(n_rows=1, n_filed=1, filed_errors=0, n_correct=1)
    assert first.new == Counts(n_rows=2, n_filed=1, filed_errors=1, n_correct=1)
    total = pooled_counts(windows)
    assert (total.n_rows, total.n_filed, total.filed_errors, total.n_correct) == (5, 3, 1, 3)
    assert total.repeat.n_rows + total.new.n_rows == total.n_rows
