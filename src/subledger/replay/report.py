"""Integer counts of a replay, per test month and seed, for all, repeat and new rows."""

from collections.abc import Iterable, Sequence

from pydantic import BaseModel, ConfigDict


class RowRecord(BaseModel):
    """The prediction for one test row. Other fields of a stored row are ignored."""

    model_config = ConfigDict(frozen=True)

    month: str
    seed: int
    truth: str
    label: str
    confidence: float
    filed: bool
    is_repeat: bool


class Counts(BaseModel):
    """Rows, filed rows, wrong filed rows and rows with the right label."""

    model_config = ConfigDict(frozen=True)

    n_rows: int = 0
    n_filed: int = 0
    filed_errors: int = 0
    n_correct: int = 0


class PooledCounts(Counts):
    """All rows, and the same counts split by whether the group key was in train."""

    repeat: Counts = Counts()
    new: Counts = Counts()


class WindowCounts(PooledCounts):
    """One candidate, one test month. `seed` is `None` once seeds are pooled."""

    month: str
    seed: int | None = None


def _count(records: Sequence[RowRecord]) -> Counts:
    return Counts(
        n_rows=len(records),
        n_filed=sum(r.filed for r in records),
        filed_errors=sum(r.filed and r.label != r.truth for r in records),
        n_correct=sum(r.label == r.truth for r in records),
    )


def count_rows(records: Iterable[RowRecord]) -> list[WindowCounts]:
    """Count the records of one candidate, one entry for each month and seed, in that order."""
    groups: dict[tuple[str, int], list[RowRecord]] = {}
    for record in records:
        groups.setdefault((record.month, record.seed), []).append(record)
    return [
        WindowCounts(
            month=month,
            seed=seed,
            **_count(rows).model_dump(),
            repeat=_count([r for r in rows if r.is_repeat]),
            new=_count([r for r in rows if not r.is_repeat]),
        )
        for (month, seed), rows in sorted(groups.items())
    ]


def _add(parts: Sequence[Counts]) -> Counts:
    return Counts(
        n_rows=sum(p.n_rows for p in parts),
        n_filed=sum(p.n_filed for p in parts),
        filed_errors=sum(p.filed_errors for p in parts),
        n_correct=sum(p.n_correct for p in parts),
    )


def pooled_counts(windows: Sequence[WindowCounts]) -> PooledCounts:
    """Sum windows over months and seeds."""
    return PooledCounts(
        **_add(windows).model_dump(),
        repeat=_add([w.repeat for w in windows]),
        new=_add([w.new for w in windows]),
    )


def pool_seeds(windows: Iterable[WindowCounts]) -> list[WindowCounts]:
    """Sum the seeds of each month, oldest month first."""
    months: dict[str, list[WindowCounts]] = {}
    for window in windows:
        months.setdefault(window.month, []).append(window)
    return [
        WindowCounts(month=month, **pooled_counts(parts).model_dump())
        for month, parts in sorted(months.items())
    ]
