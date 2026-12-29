"""Seeded synthetic cases of transfers between a user's own accounts (SPEC-006 section 1.3a).

Every account and merchant name is fictional and every record is synthetic. Amounts are integer
cents: no float is created anywhere. The same arguments give the same bytes on every platform,
because all draws come from one `random.Random(seed)` through integer methods and the file is
written as bytes.

A linked pair is one negative and one positive leg of the same amount in two accounts. The hard
situations repeat by case number, so a small file holds each of them:

- two linked pairs of the same amount in one case (two rivals), every 5th case;
- a link whose legs are 4 to 9 days apart, every 4th case;
- a record with no match that ties the amount of a transfer, every 3rd case;
- a record with no match whose amount is a few cents off a transfer, every 3rd case.

Every case also holds records with no match.
"""

import random
from dataclasses import dataclass
from datetime import date, timedelta

__all__ = ["DEFAULT_CASES", "DEFAULT_SEED", "SyntheticRecord", "generate_records", "render_csv"]

DEFAULT_CASES = 200
DEFAULT_SEED = 20261228

_HEADER = (
    "case_id",
    "record_id",
    "link_id",
    "date",
    "account",
    "description",
    "amount",
    "currency",
)
_CURRENCY = "USD"
_FIRST_DAY = date(2025, 1, 1)
_DAY_SPAN = 360
_NO_MATCH = "none"
_ACCOUNTS = ("quillmoor operating", "fernvault savings", "brindlecrest payroll", "tallowick tax")
_MERCHANTS = ("crumbhaus", "papyra", "codelume", "jetlark", "voltmere", "leasemont", "wagewell")
_OUT_WORDS = ("transfer to", "online transfer", "xfer to", "funds moved to")
_IN_WORDS = ("transfer from", "incoming transfer", "xfer from", "funds received from")
_DECOY_WORDS = ("wire", "transfer", "payment", "deposit")
_AMOUNT_RANGE_MINOR = (10_000, 5_000_000)  # cents; the upper bound is never drawn
_NEAR_MISS_MINOR = (1, 100)


@dataclass(frozen=True, slots=True)
class SyntheticRecord:
    """One line of the file. `amount` is the printed text of a signed integer number of cents."""

    case_id: str
    record_id: str
    link_id: str
    date: str
    account: str
    description: str
    amount: str
    currency: str = _CURRENCY


@dataclass(frozen=True, slots=True)
class _Draft:
    """One record before it has an id. `pair` is the number of its link in the case, or None."""

    day: int
    account: str
    description: str
    cents: int
    pair: int | None = None


def _amount_text(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    return f"{sign}{abs(cents) // 100}.{abs(cents) % 100:02d}"


def _transfer(rng: random.Random, pair: int, cents: int, start: int, gap: int) -> list[_Draft]:
    source, target = rng.sample(_ACCOUNTS, 2)
    day = start + rng.randrange(3)
    return [
        _Draft(day, source, f"{rng.choice(_OUT_WORDS)} {target}", -cents, pair),
        _Draft(day + gap, target, f"{rng.choice(_IN_WORDS)} {source}", cents, pair),
    ]


def _unmatched(rng: random.Random, cents: int, start: int, words: tuple[str, ...]) -> _Draft:
    description = f"{rng.choice(words)} {rng.choice(_MERCHANTS)} #{rng.randrange(1000, 10000)}"
    sign = rng.choice((-1, 1))
    return _Draft(start + rng.randrange(5), rng.choice(_ACCOUNTS), description, sign * cents)


def _case(rng: random.Random, index: int, start: int) -> list[_Draft]:
    first = rng.randrange(*_AMOUNT_RANGE_MINOR)
    drafts = _transfer(rng, 0, first, start, rng.randrange(3))
    pairs = 1
    if index % 5 == 0:  # two rivals: the same amount twice
        drafts += _transfer(rng, pairs, first, start, rng.randrange(3))
        pairs += 1
    elif rng.randrange(2) == 0:
        cents = rng.randrange(*_AMOUNT_RANGE_MINOR)
        drafts += _transfer(rng, pairs, cents, start, rng.randrange(3))
        pairs += 1
    if index % 4 == 0:  # a link with a gap of several days
        cents = rng.randrange(*_AMOUNT_RANGE_MINOR)
        drafts += _transfer(rng, pairs, cents, start, 4 + rng.randrange(6))
    if index % 3 == 0:  # a tied amount with no match
        drafts.append(_unmatched(rng, first, start, _DECOY_WORDS))
    if index % 3 == 1:  # a near miss
        off = rng.randrange(*_NEAR_MISS_MINOR) * rng.choice((-1, 1))
        drafts.append(_unmatched(rng, first + off, start, _DECOY_WORDS))
    for _ in range(2 + rng.randrange(3)):
        cents = rng.randrange(*_AMOUNT_RANGE_MINOR)
        drafts.append(_unmatched(rng, cents, start, ("card purchase", "invoice")))
    return drafts


def generate_records(cases: int = DEFAULT_CASES, seed: int = DEFAULT_SEED) -> list[SyntheticRecord]:
    """Return the records of `cases` cases, by case and then by date.

    Record and link ids are unique in the file, so no id is in two cases.
    """
    if cases < 0:
        msg = "cases must be 0 or more"
        raise ValueError(msg)
    rng = random.Random(seed)  # noqa: S311 - synthetic data, not cryptography
    records: list[SyntheticRecord] = []
    n_links = 0
    for index in range(cases):
        case_id = f"case-{index + 1:05d}"
        start = index * _DAY_SPAN // cases
        drafts = sorted(_case(rng, index, start), key=lambda d: (d.day, d.account, d.cents))
        links: dict[int, str] = {}
        for draft in drafts:
            link_id = _NO_MATCH
            if draft.pair is not None:
                if draft.pair not in links:
                    n_links += 1
                    links[draft.pair] = f"L{n_links:05d}"
                link_id = links[draft.pair]
            records.append(
                SyntheticRecord(
                    case_id=case_id,
                    record_id=f"r{len(records) + 1:06d}",
                    link_id=link_id,
                    date=(_FIRST_DAY + timedelta(days=draft.day)).isoformat(),
                    account=draft.account,
                    description=draft.description,
                    amount=_amount_text(draft.cents),
                )
            )
    return records


def render_csv(records: list[SyntheticRecord]) -> bytes:
    """The CSV bytes: the header, one line per record, LF line ends. No value needs quoting."""
    lines = [",".join(_HEADER)]
    lines.extend(
        ",".join(
            (
                r.case_id,
                r.record_id,
                r.link_id,
                r.date,
                r.account,
                r.description,
                r.amount,
                r.currency,
            )
        )
        for r in records
    )
    return "".join(f"{line}\n" for line in lines).encode("ascii")
