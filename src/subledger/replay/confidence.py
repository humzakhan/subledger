"""Chronological splits for the replay correctness fits (SPEC-016 1.8, 1.11 and 1.19)."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta

from subledger.replay.windows import (
    Window,
    WindowSettings,
    build_windows,
    month_index,
    month_name,
)

__all__ = ["InnerSplit", "history_months", "history_windows", "inner_split", "rolling_splits"]

_HISTORY_MONTHS = 4
_MIN_LABELS = 2


@dataclass(frozen=True, slots=True)
class InnerSplit:
    train_ids: tuple[str, ...]
    tune_ids: tuple[str, ...]
    fit_ids: tuple[str, ...]


def inner_split(rows: Sequence[tuple[str, str, str]]) -> InnerSplit | None:
    """Split outer train tuples of (row ID, day, label), keeping complete calendar months."""
    if not rows:
        return None
    ordered = sorted((date.fromisoformat(day[:10]), row_id, label) for row_id, day, label in rows)
    fit_month = ordered[-1][0].replace(day=1)
    if ordered[0][0] >= fit_month:
        return None
    tune_month = (fit_month - timedelta(days=1)).replace(day=1)
    train = [(row_id, label) for day, row_id, label in ordered if day < tune_month]
    tune = tuple(row_id for day, row_id, _ in ordered if tune_month <= day < fit_month)
    if not tune or len({label for _, label in train}) < 2:  # noqa: PLR2004 - multiclass head
        return None
    return InnerSplit(
        train_ids=tuple(row_id for row_id, _ in train),
        tune_ids=tune,
        fit_ids=tuple(row_id for day, row_id, _ in ordered if day >= fit_month),
    )


def rolling_splits(rows: Sequence[tuple[str, str, str]]) -> tuple[InnerSplit, ...]:
    """The most recent eligible month splits of the already validated outer train rows."""
    by_month: dict[date, list[tuple[str, str]]] = {}
    for day, row_id, label in sorted(
        (date.fromisoformat(day[:10]), row_id, label) for row_id, day, label in rows
    ):
        by_month.setdefault(day.replace(day=1), []).append((row_id, label))
    found: list[InnerSplit] = []
    for fit_month in reversed(by_month):
        tune_month = (fit_month - timedelta(days=1)).replace(day=1)
        if tune_month not in by_month:
            continue
        earlier = [
            pair for month, group in by_month.items() if month < tune_month for pair in group
        ]
        if len({label for _, label in earlier}) < _MIN_LABELS:
            break
        found.append(
            InnerSplit(
                train_ids=tuple(row_id for row_id, _ in earlier),
                tune_ids=tuple(row_id for row_id, _ in by_month[tune_month]),
                fit_ids=tuple(row_id for row_id, _ in by_month[fit_month]),
            )
        )
        if len(found) == _HISTORY_MONTHS:
            break
    return tuple(reversed(found))


def history_windows(
    rows: Sequence[tuple[str, str, str]], settings: WindowSettings
) -> dict[str, Window]:
    """Every month of (row ID, day, label) rows that can serve as history (SPEC-016 1.19).

    It is the ordinary window rule with a test minimum of one row.
    """
    every = settings.model_copy(update={"windows": max(len(rows), 2), "min_test": 1})
    return {window.month: window for window in build_windows(rows, every).windows}


def history_months(month: str, tune_months: int) -> tuple[str, ...]:
    """The four calendar months before the first tune month of the scored `month`."""
    first_tune = month_index(f"{month}-01") - tune_months
    return tuple(month_name(i) for i in range(first_tune - _HISTORY_MONTHS, first_tune))
