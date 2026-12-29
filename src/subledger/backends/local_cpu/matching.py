"""Match candidate pairs, their features and the one-to-one assignment (SPEC-015 section 1.7).

Pure Python and the only copy of these rules: `pairs.exact_amount@1`, `score.date_gap@1`,
`assign.one_to_one@1` and the `exact_rule` comparator all call these functions. No result
depends on the order of the records or pairs. No error message holds a record or a value.
"""

from bisect import bisect_left
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from fractions import Fraction
from typing import Final

from pydantic import BaseModel, ConfigDict

from subledger.backends.links import Pair, pair
from subledger.backends.local_cpu.featurizer import tokenize
from subledger.core import ErrorCode, JsonValue, SubledgerError

__all__ = [
    "EXACT_WINDOW_DAYS",
    "FEATURES",
    "CandidatePair",
    "MatchFields",
    "ScoredPair",
    "assign_one_to_one",
    "candidate_pairs",
    "case_records",
    "date_gap_score",
    "exact_rule_output",
    "links_output",
    "record_text",
]

EXACT_WINDOW_DAYS: Final = 5  # the window of `exact_rule`
# `out` is the record the money left (negative amount), `in` the one it reached.
FEATURES: Final = (
    "gap_days",
    "gap_sign",
    "out_rivals",
    "in_rivals",
    "out_rank",
    "in_rank",
    "shared_words_milli",
)


class MatchFields(BaseModel):
    """The `shape_config` keys that a pair is built from."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    amount_field: str
    date_field: str
    text_fields: list[str]


class CandidatePair(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    first: str  # the two record ids in sorted order
    second: str
    first_is_out: bool
    features: dict[str, int]
    first_text: str
    second_text: str
    # A candidate at least as near was cut by `max_per_record`: a person must decide.
    held: bool


@dataclass(frozen=True, slots=True)
class ScoredPair:
    first: str
    second: str
    score: float
    held: bool = False


@dataclass(frozen=True, slots=True)
class _Record:
    record_id: str
    amount: int  # minor units
    currency: str
    day: date
    values: Mapping[str, JsonValue]


def _invalid(message: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, message)


def case_records(case: Mapping[str, JsonValue]) -> list[dict[str, JsonValue]]:
    """The records of one case input, each with its own `record_id`."""
    records = case.get("records")
    if not isinstance(records, list):
        raise _invalid("A case needs a list of records.")
    found = [record for record in records if isinstance(record, dict)]
    ids = {value for record in found if isinstance(value := record.get("record_id"), str)}
    if len(found) != len(records) or len(ids) != len(records):
        raise _invalid("Each record of a case needs its own record_id.")
    return found


def _blank(value: JsonValue) -> bool:
    """A missing field. The import leaves an empty cell out of the record."""
    return value is None or value == ""


def _parse(values: Mapping[str, JsonValue], fields: MatchFields) -> _Record | None:
    """None for a record with no amount, currency or date: it gets no pair (SPEC-015 1.7).

    A value of a wrong type, a float amount among them, is refused.
    """
    money, day = values.get(fields.amount_field), values.get(fields.date_field)
    if money is not None and not isinstance(money, dict):
        raise _invalid("A record needs money as integer minor units and a currency.")
    money = money or {}
    amount, currency = money.get("amount_minor"), money.get("currency")
    if not (_blank(amount) or type(amount) is int) or not (
        _blank(currency) or isinstance(currency, str)
    ):
        raise _invalid("A record needs money as integer minor units and a currency.")
    parsed: date | None = None
    if not _blank(day):
        try:
            parsed = date.fromisoformat(day if isinstance(day, str) else "")
        except ValueError:
            raise _invalid("A record needs an ISO date.") from None
    if type(amount) is not int or not isinstance(currency, str) or not currency or parsed is None:
        return None
    return _Record(str(values["record_id"]), amount, currency, parsed, values)


def record_text(record: Mapping[str, JsonValue], fields: MatchFields) -> str:
    """One line of `name: value` parts: the date, the money and the text fields, in that order.

    Every line break and run of spaces in a value becomes one space, so a value cannot start a
    line of its own in the reranker's prompt.
    """
    parts: list[str] = []
    for name in (fields.date_field, fields.amount_field, *fields.text_fields):
        value = record.get(name)
        if isinstance(value, dict):
            value = f"{value.get('amount_minor')} {value.get('currency')}"
        if value is not None:
            parts.append(f"{name}: {' '.join(str(value).split())}")
    return "; ".join(parts)


def _words(record: _Record, fields: MatchFields) -> set[str]:
    texts = (record.values.get(name) for name in fields.text_fields)
    return set(tokenize(" ".join(text for text in texts if isinstance(text, str))))


def _partners(records: Sequence[_Record], window_days: int) -> dict[str, dict[str, int]]:
    """For each record, the records it may pair with and the date gap in days of each."""
    by_money: dict[tuple[str, int], list[_Record]] = {}
    for record in records:
        if record.amount:  # zero has no sign
            by_money.setdefault((record.currency, abs(record.amount)), []).append(record)
    found: dict[str, dict[str, int]] = {record.record_id: {} for record in records}
    for group in by_money.values():
        incoming = [record for record in group if record.amount > 0]
        for out in (record for record in group if record.amount < 0):
            for other in incoming:
                gap = abs((other.day - out.day).days)
                if gap <= window_days:
                    found[out.record_id][other.record_id] = gap
                    found[other.record_id][out.record_id] = gap
    return found


def candidate_pairs(
    records: Sequence[Mapping[str, JsonValue]],
    fields: MatchFields,
    window_days: int,
    max_per_record: int | None,
) -> list[CandidatePair]:
    """Pairs with one currency, equal absolute minor units, opposite signs and a near date.

    A record with no amount, currency or date is in no pair and in no rival or rank count.
    A pair is kept when both records have it among their `max_per_record` nearest, by date gap
    and then record id. The rival and rank features count every candidate, kept or not, and
    equal gaps have equal rank. Sorted by the two ids.
    """
    parsed = {r.record_id: r for values in records if (r := _parse(values, fields))}
    partners = _partners(list(parsed.values()), window_days)
    gaps = {key: sorted(found.values()) for key, found in partners.items()}
    nearest = {
        key: {other for _, other in sorted((g, o) for o, g in found.items())[:max_per_record]}
        for key, found in partners.items()
    }
    every = sorted({pair(key, other) for key, found in partners.items() for other in found})
    kept = [(a, b) for a, b in every if b in nearest[a] and a in nearest[b]]
    lost: dict[str, int] = {}  # record id to the smallest gap of a candidate that was cut
    for a, b in sorted(set(every) - set(kept)):
        for key in (a, b):
            lost[key] = min(partners[a][b], lost.get(key, partners[a][b]))
    pairs: list[CandidatePair] = []
    for first, second in kept:
        a, b = parsed[first], parsed[second]
        out, incoming = (a, b) if a.amount < 0 else (b, a)
        gap = partners[first][second]
        days = (incoming.day - out.day).days
        ours, theirs = _words(a, fields), _words(b, fields)
        union = len(ours | theirs)
        values = (
            gap,
            (days > 0) - (days < 0),
            len(partners[out.record_id]) - 1,
            len(partners[incoming.record_id]) - 1,
            1 + bisect_left(gaps[out.record_id], gap),
            1 + bisect_left(gaps[incoming.record_id], gap),
            1000 * len(ours & theirs) // union if union else 0,
        )
        pairs.append(
            CandidatePair(
                first=first,
                second=second,
                first_is_out=a is out,
                features=dict(zip(FEATURES, values, strict=True)),
                first_text=record_text(a.values, fields),
                second_text=record_text(b.values, fields),
                held=any(key in lost and lost[key] <= gap for key in (first, second)),
            )
        )
    return pairs


def date_gap_score(gap_days: int, window_days: int) -> float:
    return 1 - gap_days / (window_days + 1)


def assign_one_to_one(pairs: Sequence[ScoredPair], min_margin_bp: int) -> dict[Pair, float]:
    """Return the proposed links and their confidences. 0 means that a person must look.

    Each round takes the pairs that have the highest score of both their records. A chosen pair
    keeps its score when it beats every rival of either record by `min_margin_bp`; else it and
    its near rivals are proposed at 0. A record that was in such a near rival cannot be linked
    on its own later: its links are proposed at 0 too. So no tie is broken silently.
    """
    margin = Fraction(min_margin_bp, 10_000)
    left: dict[Pair, ScoredPair] = {pair(p.first, p.second): p for p in pairs}
    links: dict[Pair, float] = {}
    doubted: set[str] = set()
    while left:
        touching: dict[str, list[Pair]] = {}
        for key in sorted(left):
            for record in key:
                touching.setdefault(record, []).append(key)
        best = {record: max(left[k].score for k in keys) for record, keys in touching.items()}
        chosen = [k for k, p in sorted(left.items()) if p.score == best[k[0]] == best[k[1]]]
        before = frozenset(doubted)
        for key in chosen:
            item = left[key]
            rivals = sorted({k for record in key for k in touching[record]} - {key})
            highest = max((left[k].score for k in rivals), default=0.0)
            clear = Fraction(item.score) - Fraction(highest) >= margin
            if clear and not item.held and before.isdisjoint(key):
                links[key] = item.score
                continue
            links[key] = 0.0
            for rival in rivals:
                if Fraction(item.score) - Fraction(left[rival].score) < margin:
                    links[rival] = 0.0
                    doubted.update(rival)
        gone = {record for key in chosen for record in key}
        left = {key: item for key, item in left.items() if gone.isdisjoint(key)}
    return links


def links_output(
    links: Mapping[Pair, float], candidates: Sequence[Pair] | None = None
) -> dict[str, JsonValue]:
    """One predictor output of SPEC-007 section 1.2a, in sorted order."""
    ordered = sorted(links)
    output: dict[str, JsonValue] = {
        "links": [list(key) for key in ordered],
        "confidences": [links[key] for key in ordered],
    }
    if candidates is not None:
        output["candidates"] = [list(key) for key in sorted(candidates)]
    return output


def exact_rule_output(case: Mapping[str, JsonValue], fields: MatchFields) -> dict[str, JsonValue]:
    """`exact_rule`: a pair that is the only pair of both its records, at 1; every other at 0."""
    found = candidate_pairs(case_records(case), fields, EXACT_WINDOW_DAYS, None)
    count: dict[str, int] = {}
    for item in found:
        for record in (item.first, item.second):
            count[record] = count.get(record, 0) + 1
    links = {
        (p.first, p.second): 1.0 if count[p.first] == 1 == count[p.second] else 0.0 for p in found
    }
    return links_output(links, list(links))
