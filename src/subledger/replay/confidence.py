"""Chronological inner split for a replay correctness fit (SPEC-016 1.8)."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta

__all__ = ["InnerSplit", "inner_split", "rolling_splits"]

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
