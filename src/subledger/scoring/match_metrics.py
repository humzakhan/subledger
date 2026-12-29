"""Match metrics, automation counts and the increment, per unit (SPEC-007 section 1.2a).

Pure functions: the units come in with each case. Links are accepted by `accept_links` only.
No order of cases, records or links changes a result.
"""

from collections.abc import Hashable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction

from subledger.backends.links import (
    LinkCase,
    LinkOutput,
    Pair,
    accept_links,
    pair,
    touched_units,
    unit_lookup,
)
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.scoring.metrics import paired_delta, proportion
from subledger.scoring.models import MATCH_RULE, Automation, Increment, RungRow

__all__ = [
    "MatchRung",
    "count_distinct_unit_values",
    "count_records",
    "count_true_link_units",
    "match_increment",
    "score_match_rung",
]

_Unit = tuple[str, str]  # (case_id, smallest record id)


@dataclass(frozen=True, slots=True)
class MatchRung:
    """One rung's outputs, in the order of the cases, and its frozen threshold."""

    rung: str
    threshold: float | None
    outputs: Sequence[LinkOutput]


@dataclass(frozen=True, slots=True)
class _Tally:
    """What one rung did, as sets of units and of `(case_id, link)`."""

    units: set[_Unit]
    true_units: set[_Unit]  # units with a true link
    accepted: set[_Unit]  # touched by an accepted link
    wrong: set[_Unit]  # touched by a wrong accepted link
    missed: set[_Unit]  # with a true link that is not accepted
    review: set[_Unit]  # touched by a link for review
    true_links: set[tuple[str, Pair]]
    accepted_links: set[tuple[str, Pair]]
    candidate_links: set[tuple[str, Pair]] | None  # None unless every case gives `candidates`


def _tally(cases: Sequence[LinkCase], rung: MatchRung) -> _Tally:
    if len({case.case_id for case in cases}) != len(cases):
        raise SubledgerError(ErrorCode.E_INTERNAL, "Two cases have the same id.")
    if len(rung.outputs) != len(cases):
        raise SubledgerError(ErrorCode.E_INTERNAL, "A predictor returned the wrong case count.")
    listed = bool(cases) and all(output.candidates is not None for output in rung.outputs)
    tally = _Tally(
        *(set[_Unit]() for _ in range(6)),
        true_links=set(),
        accepted_links=set(),
        candidate_links=set() if listed else None,
    )
    for case, output in zip(cases, rung.outputs, strict=True):
        unit_of = unit_lookup(case, output)
        truth = {pair(first, second) for first, second in case.truth}
        decision = accept_links(output, rung.threshold)
        accepted, wrong = touched_units(decision.accepted, truth, unit_of)
        tally.units.update(unit_of.values())
        tally.true_units.update(unit_of[first] for first, _ in truth)
        tally.accepted.update(accepted)
        tally.wrong.update(wrong)
        tally.missed.update(unit_of[first] for first, _ in truth - set(decision.accepted))
        tally.review.update(touched_units(decision.review, truth, unit_of)[0])
        tally.true_links.update((case.case_id, link) for link in truth)
        tally.accepted_links.update((case.case_id, link) for link in decision.accepted)
        if tally.candidate_links is not None:
            tally.candidate_links.update(
                (case.case_id, pair(*ids)) for ids in output.candidates or ()
            )
    return tally


def score_match_rung(cases: Sequence[LinkCase], rung: MatchRung) -> RungRow:
    """Score one rung on the cases. Every metric is an exact proportion with a Wilson interval."""
    tally = _tally(cases, rung)
    n = len(tally.units)
    n_accepted = len(tally.accepted)
    errors = len(tally.wrong)
    n_review = len(tally.review)
    right = len(tally.accepted_links & tally.true_links)
    no_true_link = tally.units - tally.true_units
    metrics = {
        "unit_precision": proportion(n_accepted - errors, n_accepted),
        "unit_recall": proportion(
            len(tally.true_units - tally.missed - tally.wrong), len(tally.true_units)
        ),
        "link_precision": proportion(right, len(tally.accepted_links)),
        "link_recall": proportion(right, len(tally.true_links)),
        "false_link_rate": proportion(len(tally.accepted - tally.true_units), len(no_true_link)),
    }
    if tally.candidate_links is not None:
        metrics["candidate_recall"] = proportion(
            len(tally.candidate_links & tally.true_links), len(tally.true_links)
        )
    per_100 = Fraction(100, n) if n else Fraction(0)
    return RungRow(
        rung=rung.rung,
        metrics=metrics,
        automation=Automation(
            threshold=rung.threshold,
            n=n,
            n_accepted=n_accepted,
            n_review=n_review,
            accepted_errors=errors,
            achieved_coverage=proportion(n - n_review, n),
            accepted_error_rate=proportion(errors, n_accepted),
            reviews_saved_per_100=float(per_100 * (n - n_review)),
            accepted_errors_per_100=float(per_100 * errors),
            reviews_per_100=float(per_100 * n_review),
        ),
    )


def match_increment(
    cases: Sequence[LinkCase],
    candidate: MatchRung,
    rule: MatchRung,
    *,
    seed: int,
    min_units: int,
) -> Increment:
    """Return the candidate minus `exact_rule` on the same units, resampling units."""
    ours, theirs = _tally(cases, candidate), _tally(cases, rule)
    units = sorted(ours.units)
    names = [f"{index:09d}" for index in range(len(units))]
    saved = [(1, int(u not in ours.review) - int(u not in theirs.review)) for u in units]
    errors = [(1, int(u in ours.wrong) - int(u in theirs.wrong)) for u in units]
    sufficient = len(ours.true_units) >= min_units
    used = seed if sufficient else None
    return Increment(
        versus=MATCH_RULE,
        reviews_saved_per_100=paired_delta(saved, names, used),
        accepted_errors_per_100=paired_delta(errors, names, used),
        interval="unit_bootstrap",
        sufficient=sufficient,
        by_novelty=None,
    )


def count_records(cases: Sequence[LinkCase]) -> int:
    """Return the gate's `n_holdout`: the records of all cases."""
    return sum(len(members) for case in cases for members in case.units)


def count_true_link_units(cases: Sequence[LinkCase]) -> int:
    """Return the gate's `n_units`: the units that hold a true link."""
    found: set[_Unit] = set()
    for case in cases:
        unit_of = unit_lookup(case, LinkOutput(links=(), confidences=()))
        found.update(unit_of[first] for first, _ in case.truth)
    return len(found)


def count_distinct_unit_values(
    cases: Sequence[LinkCase], values: Mapping[str, Mapping[str, Hashable]]
) -> int:
    """Count the distinct `unit_fields` values over the records of units with a true link.

    `values` maps a case id to the value of each of its records, compared as `match_units`
    compares them. A record with no value is left out.
    """
    found: set[Hashable] = set()
    for case in cases:
        linked = {record for link in case.truth for record in link}
        of_case = values.get(case.case_id, {})
        for members in case.units:
            if linked.intersection(members):
                found.update(of_case[record] for record in members if record in of_case)
    return len(found)
