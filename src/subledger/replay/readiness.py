"""Whether visible rows can support a monthly replay, as counts only (SPEC-016 section 1.12).

It takes rows that the caller has already selected. It reads no file and no holdout. No result
holds a row id, a text or a field value, and a small row count is withheld.
"""

import calendar
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict

from subledger.replay.errors import ReplayError
from subledger.replay.windows import (
    MonthReason,
    WindowSettings,
    month_index,
    month_name,
    unusable_reason,
)

__all__ = [
    "FieldCompleteness",
    "MonthReadiness",
    "Readiness",
    "ReadinessRow",
    "describe",
    "published",
]

_FLOOR = 5  # the smallest row count that is published
_MANY = 10
_UNDATED = -1  # a key beside the month numbers
# Fixed: two reports with different thresholds or tuning lengths give a withheld count back.
_SETTINGS = WindowSettings(tune_months=2, min_test=50, min_tune=100, min_train=100)


@dataclass(frozen=True, slots=True)
class ReadinessRow:
    """One visible row. `missing` names the input fields with no value."""

    split: Literal["train", "dev"]
    day: str | None
    category: str
    missing: tuple[str, ...]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class FieldCompleteness(_Model):
    field: str
    n_present: int | None
    n_missing: int | None


class MonthReadiness(_Model):
    """One calendar month. A None count or list is withheld."""

    month: str
    status: Literal["usable", "no_rows"] | MonthReason
    n_rows: int | None
    n_days_with_rows: int | None
    n_days: int
    train_through: str | None  # the last month the train part reaches
    n_earlier_months: int  # months with a row in the train part
    n_earlier_rows_at_least: int
    n_tune_rows_at_least: int
    categories_by_earlier_rows: dict[str, int] | None  # categories per bin, not rows
    missing_categories: list[int] | None
    rare_categories: list[int] | None
    n_rows_missing_category: int | None
    n_rows_rare_category: int | None


class Readiness(_Model):
    n_visible: int | None
    n_train: int | None
    n_dev: int | None
    fields: list[FieldCompleteness]
    chronology: Literal["available", "unknown"]
    n_undated: int | None
    months: list[MonthReadiness]
    decision_months: list[str]


def published(count: int) -> int | None:
    """Return a row count, or None when it is positive and under the floor."""
    return count if count == 0 or count >= _FLOOR else None


def _safe(count: int, total: int) -> bool:
    """Whether a count and its complement may both be shown."""
    return all(part == 0 or part >= _FLOOR for part in (count, total - count))


def _hidden(counts: dict[int, int]) -> set[int]:
    """The keys with a withheld count: each small one, and the smallest of the others."""
    small = {key for key, count in counts.items() if 0 < count < _FLOOR}
    others = sorted((count, key) for key, count in counts.items() if count >= _FLOOR)
    return small | {others[0][1]} if small and others else small


def _month_of(day: str | None) -> int:
    if day is None:
        return _UNDATED
    try:
        return month_index(day)
    except ReplayError:
        return _UNDATED


def _month(
    month: int,
    by_month: dict[int, list[ReadinessRow]],
    hidden: set[int],
    categories: Sequence[str],
) -> MonthReadiness:
    test = by_month.get(month, [])
    tune_start = month - _SETTINGS.tune_months
    earlier = [m for m in sorted(by_month) if m != _UNDATED and m < tune_start]
    tune_months = range(tune_start, month)
    train = Counter(row.category for m in earlier for row in by_month[m])
    published_train = Counter(
        row.category for m in earlier if m not in hidden for row in by_month[m]
    )
    n_train = sum(published_train.values())
    n_tune = sum(len(by_month.get(m, [])) for m in tune_months if m not in hidden)
    # A withheld month never counts toward a threshold, so a status cannot give its count back.
    reason = unusable_reason(len(test), n_tune, n_train, len(published_train), _SETTINGS)
    missing = [i for i, name in enumerate(categories) if train[name] == 0]
    rare = [i for i, name in enumerate(categories) if 0 < train[name] < _FLOOR]
    some = sum(_FLOOR <= train[name] < _MANY for name in categories)
    n_missing = sum(row.category in {categories[i] for i in missing} for row in test)
    n_rare = sum(row.category in {categories[i] for i in rare} for row in test)
    parts = (n_missing, n_rare, len(test) - n_missing - n_rare)
    shown = month not in hidden
    # An audit over a withheld month gives its count back beside the published months.
    audit = hidden.isdisjoint(earlier)
    rows_shown = audit and shown and all(part == 0 or part >= _FLOOR for part in parts)
    year, number = divmod(month, 12)
    return MonthReadiness(
        month=month_name(month),
        status="no_rows" if not test else reason or "usable",
        n_rows=len(test) if shown else None,
        n_days_with_rows=len({str(row.day)[:10] for row in test}) if shown else None,
        n_days=calendar.monthrange(year, number + 1)[1],
        train_through=month_name(earlier[-1]) if earlier else None,
        n_earlier_months=len(earlier),
        n_earlier_rows_at_least=n_train,
        n_tune_rows_at_least=n_tune,
        categories_by_earlier_rows={
            "0": len(missing),
            "1-4": len(rare),
            "5-9": some,
            "10+": len(categories) - len(missing) - len(rare) - some,
        }
        if audit
        else None,
        missing_categories=missing if audit else None,
        rare_categories=rare if audit else None,
        n_rows_missing_category=n_missing if rows_shown else None,
        n_rows_rare_category=n_rare if rows_shown else None,
    )


def describe(
    rows: Sequence[ReadinessRow],
    *,
    fields: Sequence[str],
    categories: Sequence[str],
    chronological: bool,
) -> Readiness:
    """Count the rows. With `chronological` false, no month is reported."""
    by_month: dict[int, list[ReadinessRow]] = {}
    for row in rows:
        key = _month_of(row.day) if chronological else _UNDATED
        by_month.setdefault(key, []).append(row)
    counts = {key: len(found) for key, found in by_month.items()}
    hidden = _hidden(counts) if chronological else set[int]()
    total = len(rows)
    # Any total gives a withheld count back by subtraction.
    hide_total = bool(hidden) or 0 < total < _FLOOR
    n_dev = sum(row.split == "dev" for row in rows)
    # A month with few train or dev rows can be worked out from the split totals.
    split_shown = (
        not hide_total
        and _safe(n_dev, total)
        and all(
            _safe(sum(r.split == "dev" for r in found), len(found)) for found in by_month.values()
        )
    )
    completeness: list[FieldCompleteness] = []
    for name in fields:
        n_missing = sum(name in row.missing for row in rows)
        show = not hide_total and _safe(n_missing, total)
        completeness.append(
            FieldCompleteness(
                field=name,
                n_present=total - n_missing if show else None,
                n_missing=n_missing if show else None,
            )
        )
    dated = sorted(key for key in by_month if key != _UNDATED)
    calendar_months = range(dated[0], dated[-1] + 1) if dated else range(0)
    months = [_month(m, by_month, hidden, categories) for m in calendar_months]
    return Readiness(
        n_visible=None if hide_total else total,
        n_train=total - n_dev if split_shown else None,
        n_dev=n_dev if split_shown else None,
        fields=completeness,
        chronology="available" if chronological else "unknown",
        n_undated=None if not chronological or _UNDATED in hidden else counts.get(_UNDATED, 0),
        months=months,
        decision_months=[item.month for item in months if item.status == "usable"],
    )
