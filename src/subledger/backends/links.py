"""Links between the records of a case: the only Match accept code (SPEC-007 section 1.2a).

The scorer, the threshold choice and the chain use `accept_links`. No sklearn. No error message
here holds a record id.
"""

from collections.abc import Collection, Hashable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    StrictStr,
    ValidationError,
    model_validator,
)

from subledger.backends.threshold import decide
from subledger.core import ErrorCode, SubledgerError

__all__ = [
    "LinkCase",
    "LinkDecision",
    "LinkOutput",
    "Pair",
    "accept_links",
    "check_case_ids",
    "pair",
    "parse_link_output",
    "select_link_threshold",
    "touched_units",
    "unit_lookup",
]

Pair = tuple[str, str]  # two record ids of one case, the smaller first
_Ids = tuple[StrictStr, StrictStr]
_Confidence = Annotated[float, Field(strict=True, allow_inf_nan=False)]


def pair(first: str, second: str) -> Pair:
    """Return the link between two records in its one spelling."""
    return (first, second) if first <= second else (second, first)


def _bad_output() -> SubledgerError:
    return SubledgerError(ErrorCode.E_INTERNAL, "A predictor returned an invalid link output.")


class LinkOutput(BaseModel):
    """What a Match predictor returns for one case."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    links: tuple[_Ids, ...]
    confidences: tuple[_Confidence, ...]
    candidates: tuple[_Ids, ...] | None = None  # every pair that candidate generation kept

    @model_validator(mode="after")
    def _check(self) -> "LinkOutput":
        if len(self.links) != len(self.confidences):
            raise ValueError("links and confidences differ in length")
        for pairs in (self.links, self.candidates or ()):
            found = {pair(first, second) for first, second in pairs if first != second}
            if len(found) != len(pairs):
                raise ValueError("a pair names one record twice or occurs twice")
        return self


@dataclass(frozen=True, slots=True)
class LinkCase:
    """The truth of one case. No model output has a say in it."""

    case_id: str  # unique among the cases scored together
    truth: Collection[tuple[str, str]]  # the true links
    units: Sequence[Collection[str]]  # `match_units` of the true links: every record in one unit


@dataclass(frozen=True, slots=True)
class LinkDecision:
    accepted: tuple[Pair, ...]  # sorted
    review: tuple[Pair, ...]  # sorted


def check_case_ids(cases: Sequence[LinkCase]) -> None:
    """`E_INTERNAL` when two cases share an id: their units would be counted as one."""
    if len({case.case_id for case in cases}) != len(cases):
        raise SubledgerError(ErrorCode.E_INTERNAL, "Two cases have the same id.")


def parse_link_output(raw: Mapping[str, JsonValue], records: Collection[str]) -> LinkOutput:
    """Validate one predictor output against the record ids of its case, else `E_INTERNAL`."""
    try:
        output = LinkOutput.model_validate(raw)
    except ValidationError:
        raise _bad_output() from None  # the cause would hold record ids
    known = set(records)
    named = (*output.links, *(output.candidates or ()))
    if any(record not in known for ids in named for record in ids):
        raise _bad_output()
    return output


def accept_links(output: LinkOutput, threshold: float | None) -> LinkDecision:
    """Accept a link when its confidence is above zero and `decide` accepts it (REQ-007-48)."""
    accepted: list[Pair] = []
    review: list[Pair] = []
    for (first, second), confidence in zip(output.links, output.confidences, strict=True):
        keep = confidence > 0 and decide(confidence, threshold)
        (accepted if keep else review).append(pair(first, second))
    return LinkDecision(tuple(sorted(accepted)), tuple(sorted(review)))


def unit_lookup(case: LinkCase, output: LinkOutput) -> dict[str, tuple[str, str]]:
    """Map each record of the case to its unit, named `(case_id, smallest record id)`.

    `E_INTERNAL` when the units overlap, a true link does not lie in one unit, or the output
    names a record that is in no unit.
    """
    lookup: dict[str, tuple[str, str]] = {}
    for members in case.units:
        for record in members:
            if record in lookup:
                raise SubledgerError(ErrorCode.E_INTERNAL, "Two units of a case overlap.")
            lookup[record] = (case.case_id, min(members))
    if any(
        first == second or first not in lookup or lookup.get(first) != lookup.get(second)
        for first, second in case.truth
    ):
        raise SubledgerError(ErrorCode.E_INTERNAL, "A true link does not lie in one unit.")
    named = (*output.links, *(output.candidates or ()))
    if any(record not in lookup for ids in named for record in ids):
        raise _bad_output()
    return lookup


def touched_units[Unit: Hashable](
    links: Collection[Pair], truth: Collection[Pair], unit_of: Mapping[str, Unit]
) -> tuple[set[Unit], set[Unit]]:
    """Return the units the links touch, and those of them that a wrong link touches."""
    touched: set[Unit] = set()
    wrong: set[Unit] = set()
    for link in links:
        units = {unit_of[link[0]], unit_of[link[1]]}
        touched |= units
        if link not in truth:
            wrong |= units
    return touched, wrong


def select_link_threshold(
    cases: Sequence[tuple[LinkCase, LinkOutput]], max_accepted_error: str | Fraction
) -> float | None:
    """Return the lowest distinct dev confidence that meets the limit, else None (REQ-007-48).

    The limit applies to `1 - unit_precision`. `cases` are dev cases only. `max_accepted_error`
    is a decimal string such as `"0.1"`, as in `select_threshold`.
    """
    limit = Fraction(max_accepted_error)
    check_case_ids([case for case, _ in cases])
    truths: list[set[Pair]] = []
    lookups: list[dict[str, tuple[str, str]]] = []
    ranked: list[tuple[float, int, Pair]] = []
    for index, (case, output) in enumerate(cases):
        lookups.append(unit_lookup(case, output))
        truths.append({pair(first, second) for first, second in case.truth})
        confidences = {
            pair(*ids): confidence
            for ids, confidence in zip(output.links, output.confidences, strict=True)
        }
        # A threshold of 0.0 keeps exactly the links that any threshold could accept.
        ranked += [(confidences[link], index, link) for link in accept_links(output, 0.0).accepted]
    ranked.sort(key=lambda item: -item[0])

    lowest: float | None = None
    touched: set[tuple[str, str]] = set()
    wrong: set[tuple[str, str]] = set()
    # Walk from the highest confidence down. A cut is complete after the last link of a tie group.
    # Unit precision is not monotonic, so every cut is tried.
    for position, (confidence, index, link) in enumerate(ranked):
        more, bad = touched_units((link,), truths[index], lookups[index])
        touched |= more
        wrong |= bad
        if position + 1 < len(ranked) and ranked[position + 1][0] == confidence:
            continue
        if Fraction(len(wrong), len(touched)) <= limit:
            lowest = confidence
    return lowest
