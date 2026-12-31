"""Month windows: test one month, tune on the months before it, train on all earlier rows."""

from collections.abc import Iterable
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from subledger.replay.errors import ReplayError

_DATE_LENGTH = len("YYYY-MM-DD")
_MIN_LABELS = 2
_MIN_WINDOWS = 2

MonthReason = Literal["too_few_test", "too_few_tune", "too_few_train", "one_label"]


class WindowSettings(BaseModel):
    """How windows are built and when a month is usable."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    windows: int = Field(default=8, ge=_MIN_WINDOWS)
    tune_months: int = Field(default=2, ge=1)
    min_test: int = Field(default=50, ge=1)
    min_tune: int = Field(default=100, ge=1)
    min_train: int = Field(default=100, ge=1)


class Window(BaseModel):
    """One usable test month and the row ids of its three parts, in date order."""

    model_config = ConfigDict(frozen=True)

    month: str
    train_ids: tuple[str, ...]
    tune_ids: tuple[str, ...]
    test_ids: tuple[str, ...]


class PassedMonth(BaseModel):
    """A month that is not usable, with the first rule it fails and its counts."""

    model_config = ConfigDict(frozen=True)

    month: str
    reason: MonthReason
    n_test: int
    n_tune: int
    n_train: int
    n_train_labels: int


class WindowPlan(BaseModel):
    """The windows and the months passed over, both oldest first."""

    model_config = ConfigDict(frozen=True)

    windows: tuple[Window, ...]
    passed_over: tuple[PassedMonth, ...]


def month_index(iso_date: str) -> int:
    """Return `year * 12 + month - 1` for an ISO date or date-time."""
    try:
        if len(iso_date) > _DATE_LENGTH and iso_date[_DATE_LENGTH] not in "T ":
            raise ValueError
        day = date.fromisoformat(iso_date[:_DATE_LENGTH])
    except ValueError:
        raise ReplayError("A row has a date that is not an ISO date.") from None
    return day.year * 12 + day.month - 1


def month_name(index: int) -> str:
    year, month = divmod(index, 12)
    return f"{year:04d}-{month + 1:02d}"


def unusable_reason(
    n_test: int, n_tune: int, n_train: int, n_labels: int, settings: WindowSettings
) -> MonthReason | None:
    """Return the first rule a test month fails, or None when it is usable."""
    if n_test < settings.min_test:
        return "too_few_test"
    if n_tune < settings.min_tune:
        return "too_few_tune"
    if n_train < settings.min_train:
        return "too_few_train"
    return "one_label" if n_labels < _MIN_LABELS else None


def build_windows(
    rows: Iterable[tuple[str, str, str]], settings: WindowSettings | None = None
) -> WindowPlan:
    """Build the last usable windows from `(row_id, iso_date, label)` rows.

    The calendar is walked from the latest month back until enough usable months are found. A
    month with no row counts as a month. Fewer than two usable months raise `ReplayError`.
    """
    used = settings or WindowSettings()
    ordered = sorted((day, row_id, label) for row_id, day, label in rows)
    if len({row_id for _, row_id, _ in ordered}) != len(ordered):
        raise ReplayError("Row ids must be unique.")
    by_month: dict[int, list[tuple[str, str]]] = {}
    for day, row_id, label in ordered:
        by_month.setdefault(month_index(day), []).append((row_id, label))

    found: list[Window] = []
    passed: list[PassedMonth] = []
    first = min(by_month, default=0)
    last = max(by_month, default=-1)
    for month in range(last, first - 1, -1):
        if len(found) == used.windows:
            break
        tune_start = month - used.tune_months
        train = [row for m in sorted(by_month) if m < tune_start for row in by_month[m]]
        tune = [row for m in range(tune_start, month) for row in by_month.get(m, [])]
        test = by_month.get(month, [])
        n_labels = len({label for _, label in train})
        reason = unusable_reason(len(test), len(tune), len(train), n_labels, used)
        if reason is None:
            found.append(
                Window(
                    month=month_name(month),
                    train_ids=tuple(row_id for row_id, _ in train),
                    tune_ids=tuple(row_id for row_id, _ in tune),
                    test_ids=tuple(row_id for row_id, _ in test),
                )
            )
        else:
            passed.append(
                PassedMonth(
                    month=month_name(month),
                    reason=reason,
                    n_test=len(test),
                    n_tune=len(tune),
                    n_train=len(train),
                    n_train_labels=n_labels,
                )
            )
    if len(found) < _MIN_WINDOWS:
        raise ReplayError("A replay needs at least two usable months.")
    return WindowPlan(windows=tuple(reversed(found)), passed_over=tuple(reversed(passed)))
