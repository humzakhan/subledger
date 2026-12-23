"""Seeded synthetic transaction generator for the Classify example task (SPEC-004 section 1.6).

Every merchant word is fictional and every row is synthetic. Amounts are integer cents: no float
is created anywhere. The same arguments give the same bytes on every platform, because all draws
come from one `random.Random(seed)` through integer methods and the file is written as bytes.
"""

import numbers
import random
from dataclasses import dataclass
from datetime import date, timedelta

from subledger.core.errors import ErrorCode, SubledgerError
from tools.synth_classify.profiles import DEFAULT_PROFILE, Profile

__all__ = [
    "DEFAULT_AMBIGUOUS_PCT",
    "DEFAULT_ROWS",
    "DEFAULT_SEED",
    "SyntheticRow",
    "generate_rows",
    "render_csv",
]

DEFAULT_ROWS = 1000
DEFAULT_SEED = 20261221
DEFAULT_AMBIGUOUS_PCT = 3

_CURRENCY = "USD"
_FIRST_DAY = date(2025, 1, 1)
_DAY_SPAN = 365
_AMOUNT_RANGE_MINOR = (100, 500_000)  # cents; the upper bound is never drawn
_MAX_WORDS = 3


@dataclass(frozen=True, slots=True)
class SyntheticRow:
    """One synthetic transaction. `amount` is the printed text of an integer number of cents."""

    date: str
    description: str
    amount: str
    currency: str
    label: str


def _minor_units(value: object) -> int:
    """An amount bound as an integer. A float is refused, never rounded (REQ-005-23)."""
    if isinstance(value, numbers.Real) and not isinstance(value, numbers.Integral):
        message = "An amount is a whole number of minor units, never a float."
        raise SubledgerError(ErrorCode.E_MONEY_FLOAT, message)
    if not isinstance(value, int) or isinstance(value, bool):
        message = "An amount is a whole number of minor units."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    return value


def _draw_row(
    rng: random.Random, profile: Profile, bounds: tuple[int, int], *, ambiguous: bool
) -> SyntheticRow:
    if ambiguous:
        description = rng.choice(profile.ambiguous_words)
        label = rng.choice(profile.labels)
    else:
        label = rng.choice(profile.labels)
        words = rng.sample(profile.vocabulary[label], 1 + rng.randrange(_MAX_WORDS))
        description = " ".join(words)
        if rng.randrange(2) == 0:
            description = f"{description} #{rng.randrange(1000, 10000)}"
    day = _FIRST_DAY + timedelta(days=rng.randrange(_DAY_SPAN))
    cents = rng.randrange(*bounds)
    return SyntheticRow(
        date=day.isoformat(),
        description=description,
        amount=f"{cents // 100}.{cents % 100:02d}",
        currency=_CURRENCY,
        label=label,
    )


def generate_rows(
    rows: int = DEFAULT_ROWS,
    seed: int = DEFAULT_SEED,
    ambiguous_pct: int = DEFAULT_AMBIGUOUS_PCT,
    *,
    profile: Profile = DEFAULT_PROFILE,
    amount_range_minor: tuple[int, int] = _AMOUNT_RANGE_MINOR,
) -> list[SyntheticRow]:
    """Return `rows` rows, unique on (date, description, amount). A repeated row is redrawn.

    Exactly `rows * ambiguous_pct // 100` rows get an ambiguous description and a random label.
    """
    if rows < 0 or not 0 <= ambiguous_pct <= 100:  # noqa: PLR2004 - 100 percent
        msg = "rows must be 0 or more and ambiguous_pct must be from 0 to 100"
        raise ValueError(msg)
    low, high = amount_range_minor
    bounds = (_minor_units(low), _minor_units(high))
    rng = random.Random(seed)  # noqa: S311 - synthetic data, not cryptography
    ambiguous = frozenset(rng.sample(range(rows), rows * ambiguous_pct // 100))
    seen: set[tuple[str, str, str]] = set()
    result: list[SyntheticRow] = []
    while len(result) < rows:
        row = _draw_row(rng, profile, bounds, ambiguous=len(result) in ambiguous)
        key = (row.date, row.description, row.amount)
        if key not in seen:
            seen.add(key)
            result.append(row)
    return result


def render_csv(rows: list[SyntheticRow], profile: Profile = DEFAULT_PROFILE) -> bytes:
    """The CSV bytes: the header, one line per row, LF line ends. No value needs quoting."""
    lines = [",".join(("date", "description", "amount", "currency", profile.label_field))]
    lines.extend(
        ",".join((row.date, row.description, row.amount, row.currency, row.label)) for row in rows
    )
    return "".join(f"{line}\n" for line in lines).encode("ascii")
