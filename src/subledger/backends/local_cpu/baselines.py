"""The three counting baselines (SPEC-009 1.4). Integer counting, no sklearn.

Every input is a `(row, label)` pair from the train split. `labels` order breaks ties.
Each returned model is the content of the rung's JSON file. Two keys go beyond the SPEC-009 1.3
listing so that a predictor can run from the artifact alone: `rules.json` also holds `text_fields`
and the fallback share, and `payee.json` also holds `payee_field`.
"""

from collections import Counter
from collections.abc import Mapping, Sequence
from fractions import Fraction

from pydantic import BaseModel, ConfigDict

from subledger.backends.local_cpu.featurizer import row_text, tokenize
from subledger.core import JsonValue
from subledger.shapes.classify import payee_key

__all__ = [
    "MajorityFile",
    "PayeeEntry",
    "PayeeFile",
    "Rule",
    "RulesFile",
    "TrainRow",
    "build_keyword_rules",
    "build_majority",
    "build_payee_lookup",
    "payee_of",
]

type TrainRow = tuple[Mapping[str, JsonValue], str]

_MIN_TOKEN_ROWS = 3
_RULES_PER_LABEL = 3


class _File(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class MajorityFile(_File):
    label: str
    share_num: int
    share_den: int


class Rule(_File):
    token: str
    label: str
    num: int
    den: int


class RulesFile(_File):
    rules: list[Rule]
    fallback: str
    fallback_share_num: int
    fallback_share_den: int
    text_fields: list[str]


class PayeeEntry(_File):
    label: str
    num: int
    den: int


class PayeeFile(_File):
    entries: dict[str, PayeeEntry]
    fallback: str
    fallback_share_num: int
    fallback_share_den: int
    payee_field: str


def payee_of(row: Mapping[str, JsonValue], payee_field: str) -> str:
    """Return the payee key of a row; "" when the field is missing or has no payee text."""
    value = row.get(payee_field)
    return payee_key(value) if isinstance(value, str) else ""


def _modal(counts: Mapping[str, int], labels: Sequence[str]) -> str:
    # `max` keeps the first of equal values, so `labels` order breaks ties.
    return max(labels, key=lambda label: counts.get(label, 0))


def build_majority(rows: Sequence[TrainRow], labels: Sequence[str]) -> MajorityFile:
    """Return the label with the most train rows and its share. `rows` must not be empty."""
    counts = Counter(label for _, label in rows)
    label = _modal(counts, labels)
    return MajorityFile(label=label, share_num=counts[label], share_den=len(rows))


def build_keyword_rules(
    rows: Sequence[TrainRow], labels: Sequence[str], text_fields: Sequence[str]
) -> RulesFile:
    """Build the rules by counting: rows that hold a token, per label."""
    by_token: dict[str, Counter[str]] = {}
    for row, label in rows:
        for token in set(tokenize(row_text(row, text_fields))):
            by_token.setdefault(token, Counter())[label] += 1
    candidates: list[Rule] = []
    for token, counts in by_token.items():
        total = counts.total()
        if total >= _MIN_TOKEN_ROWS:
            best = _modal(counts, labels)
            candidates.append(Rule(token=token, label=best, num=counts[best], den=total))
    candidates.sort(key=lambda rule: (-Fraction(rule.num, rule.den), -rule.den, rule.token))
    kept: Counter[str] = Counter()
    rules: list[Rule] = []
    for rule in candidates:
        if kept[rule.label] < _RULES_PER_LABEL:
            kept[rule.label] += 1
            rules.append(rule)
    majority = build_majority(rows, labels)
    return RulesFile(
        rules=rules,
        fallback=majority.label,
        fallback_share_num=majority.share_num,
        fallback_share_den=majority.share_den,
        text_fields=list(text_fields),
    )


def build_payee_lookup(
    rows: Sequence[TrainRow], labels: Sequence[str], payee_field: str
) -> PayeeFile:
    """Count labels per payee key over the train rows. Rows with an empty key are skipped."""
    by_key: dict[str, Counter[str]] = {}
    for row, label in rows:
        key = payee_of(row, payee_field)
        if key:
            by_key.setdefault(key, Counter())[label] += 1
    entries: dict[str, PayeeEntry] = {}
    for key in sorted(by_key):
        counts = by_key[key]
        best = _modal(counts, labels)
        entries[key] = PayeeEntry(label=best, num=counts[best], den=counts.total())
    majority = build_majority(rows, labels)
    return PayeeFile(
        entries=entries,
        fallback=majority.label,
        fallback_share_num=majority.share_num,
        fallback_share_den=majority.share_den,
        payee_field=payee_field,
    )
