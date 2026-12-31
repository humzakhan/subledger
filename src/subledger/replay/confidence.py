"""Chronological inner split for a replay correctness fit (SPEC-016 1.8)."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta

__all__ = ["InnerSplit", "inner_split"]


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
