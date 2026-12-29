"""The selection rule: choose on the earlier months, then confirm on the latest ones.

Accuracies and filed shares are compared by cross-multiplied integers, never by floats. A share
of rows is compared, not a row count, so a candidate with more seeds gets no advantage. With
the same number of rows on both sides this is the comparison of the counts.
"""

from collections.abc import Mapping, Sequence
from fractions import Fraction
from typing import Literal

from pydantic import BaseModel, ConfigDict

from subledger.replay.errors import ReplayError
from subledger.replay.report import PooledCounts, WindowCounts, pool_seeds, pooled_counts

ChoiceReason = Literal[
    "winner",
    "no_candidate_qualified",
    "confirmation_failed",
    "too_few_months",
    "reference_incomplete",
]
Failure = Literal[
    "not_more_filed",
    "accuracy_lower",
    "error_over_limit",
    "too_few_good_months",
    "missing_months",
]


class CandidateVerdict(BaseModel):
    """Why one candidate did or did not qualify on the earlier months."""

    model_config = ConfigDict(frozen=True)

    name: str
    is_reference: bool = False
    qualified: bool = False
    failures: tuple[Failure, ...] = ()
    good_months: int = 0
    totals: PooledCounts | None = None


class Choice(BaseModel):
    """The result of the rule. `winner` is set only when the chosen one is confirmed."""

    model_config = ConfigDict(frozen=True)

    winner: str | None = None
    chosen: str | None = None
    reason: ChoiceReason
    choose_months: tuple[str, ...]
    confirm_months: tuple[str, ...]
    confirm_failures: tuple[Failure, ...] = ()
    verdicts: tuple[CandidateVerdict, ...]


def _files_at_least(a: PooledCounts | WindowCounts, b: PooledCounts | WindowCounts) -> bool:
    return a.n_filed * b.n_rows >= b.n_filed * a.n_rows


def _failures(mine: PooledCounts, reference: PooledCounts, limit: Fraction) -> list[Failure]:
    """The three conditions on pooled counts."""
    failed: list[Failure] = []
    if mine.n_filed * reference.n_rows <= reference.n_filed * mine.n_rows:
        failed.append("not_more_filed")
    right = mine.n_filed - mine.filed_errors
    reference_right = reference.n_filed - reference.filed_errors
    if right * reference.n_filed < reference_right * mine.n_filed:
        failed.append("accuracy_lower")
    if mine.filed_errors * limit.denominator > limit.numerator * mine.n_filed:
        failed.append("error_over_limit")
    return failed


def choose(  # noqa: PLR0913, PLR0917 - the parts of one rule
    candidates: Mapping[str, Sequence[WindowCounts]],
    reference: str,
    error_limit: Fraction,
    confirm_months: int = 3,
    planned: Sequence[str] = (),
    wanted: int = 0,
) -> Choice:
    """Apply the rule. `candidates` is in list order, and holds the reference too.

    The months are the `planned` ones and all months that any candidate has, so a month that no
    candidate finished still counts. A candidate that lacks one of them cannot qualify. Fewer
    months than `wanted` give no winner. A candidate needs to file at least as much as the
    reference in more than half of the earlier months (3 of 5).
    """
    if reference not in candidates:
        raise ReplayError("The reference is not one of the candidates.")
    if confirm_months < 1:
        raise ReplayError("confirm_months must be 1 or more.")
    by_name = {name: {w.month: w for w in pool_seeds(ws)} for name, ws in candidates.items()}
    months = sorted({*planned, *(month for windows in by_name.values() for month in windows)})
    earlier = tuple(months[:-confirm_months])
    latest = tuple(months[-confirm_months:])

    def stop(reason: ChoiceReason) -> Choice:
        verdicts = tuple(
            CandidateVerdict(name=name, is_reference=name == reference) for name in candidates
        )
        return Choice(
            reason=reason, choose_months=earlier, confirm_months=latest, verdicts=verdicts
        )

    if not earlier or len(months) < wanted:
        return stop("too_few_months")
    base = by_name[reference]
    if any(month not in base for month in months):
        return stop("reference_incomplete")

    base_earlier = pooled_counts([base[m] for m in earlier])
    needed = len(earlier) // 2 + 1
    verdicts: list[CandidateVerdict] = []
    for name, windows in by_name.items():
        if name == reference:
            verdicts.append(CandidateVerdict(name=name, is_reference=True, totals=base_earlier))
            continue
        if any(month not in windows for month in months):
            verdicts.append(CandidateVerdict(name=name, failures=("missing_months",)))
            continue
        totals = pooled_counts([windows[m] for m in earlier])
        failed = _failures(totals, base_earlier, error_limit)
        good = sum(_files_at_least(windows[m], base[m]) for m in earlier)
        if good < needed:
            failed.append("too_few_good_months")
        verdicts.append(
            CandidateVerdict(
                name=name,
                qualified=not failed,
                failures=tuple(failed),
                good_months=good,
                totals=totals,
            )
        )

    # Most filed, then fewest errors. `min` keeps the first of equals, which is list order.
    qualified = [(v.name, v.totals) for v in verdicts if v.qualified and v.totals is not None]
    if not qualified:
        return Choice(
            reason="no_candidate_qualified",
            choose_months=earlier,
            confirm_months=latest,
            verdicts=tuple(verdicts),
        )
    chosen = min(
        qualified,
        key=lambda item: (
            -Fraction(item[1].n_filed, item[1].n_rows),
            Fraction(item[1].filed_errors, item[1].n_rows),
        ),
    )[0]
    confirm_failed = _failures(
        pooled_counts([by_name[chosen][m] for m in latest]),
        pooled_counts([base[m] for m in latest]),
        error_limit,
    )
    return Choice(
        winner=None if confirm_failed else chosen,
        chosen=chosen,
        reason="confirmation_failed" if confirm_failed else "winner",
        choose_months=earlier,
        confirm_months=latest,
        confirm_failures=tuple(confirm_failed),
        verdicts=tuple(verdicts),
    )
