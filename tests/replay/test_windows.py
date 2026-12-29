from datetime import date

import pytest

from subledger.replay import ReplayError, WindowSettings, build_windows

SMALL = WindowSettings(windows=3, min_test=2, min_tune=4, min_train=4)


def _rows(counts: dict[int, int]) -> list[tuple[str, str, str]]:
    return [
        (f"r{month}_{i}", date(2025, month, 1 + i).isoformat(), "a" if i % 2 else "b")
        for month, n in counts.items()
        for i in range(n)
    ]


def test_req_016_01_months_never_train_on_the_future() -> None:
    rows = _rows({1: 4, 2: 4, 3: 4, 4: 4, 5: 4, 6: 4, 7: 1, 8: 4})
    dates = {row_id: day[:7] for row_id, day, _ in rows}

    plan = build_windows(reversed(rows), SMALL)

    assert [w.month for w in plan.windows] == ["2025-05", "2025-06", "2025-08"]
    assert [(p.month, p.reason) for p in plan.passed_over] == [("2025-07", "too_few_test")]
    for window in plan.windows:
        assert window.train_ids
        assert window.tune_ids
        assert all(dates[i] == window.month for i in window.test_ids)
        assert all(dates[i] < window.month for i in window.train_ids + window.tune_ids)
        assert max(dates[i] for i in window.train_ids) < min(dates[i] for i in window.tune_ids)
    with pytest.raises(ReplayError) as refused:
        build_windows(_rows({1: 4, 2: 4, 3: 4, 4: 4}), SMALL)
    assert refused.value.code == "E_VALIDATION"
