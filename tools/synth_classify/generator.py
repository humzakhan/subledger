"""Seeded synthetic transaction generator for the Classify example task (SPEC-004 section 1.6).

Every merchant word is fictional and every row is synthetic. Amounts are integer cents: no float
is created anywhere. The same arguments give the same bytes on every platform, because all draws
come from one `random.Random(seed)` through integer methods and the file is written as bytes.
"""

import random
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from types import MappingProxyType

__all__ = [
    "AMBIGUOUS_WORDS",
    "DEFAULT_AMBIGUOUS_PCT",
    "DEFAULT_ROWS",
    "DEFAULT_SEED",
    "HEADER",
    "LABELS",
    "MERCHANT_WORDS",
    "SyntheticRow",
    "generate_rows",
    "render_csv",
]

DEFAULT_ROWS = 1000
DEFAULT_SEED = 20261221
DEFAULT_AMBIGUOUS_PCT = 3

HEADER: tuple[str, ...] = ("date", "description", "amount", "currency", "category")

# Six fictional merchant words for each label of the example task. No word appears twice, none
# holds a digit or a comma, and none is one of the ambiguous words.
MERCHANT_WORDS: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {
        "meals": ("brambleby", "noodlery", "crumbhaus", "saucepot", "tiffinly", "plumfork"),
        "office_supplies": ("papyra", "staplemint", "inkwellow", "clipstead", "tonerly", "foldery"),
        "software": ("codelume", "bytefern", "stackwren", "appquill", "cloudmoss", "devlantern"),
        "travel": ("jetlark", "railwisp", "cabnimbus", "innhaven", "farepine", "tripsorrel"),
        "utilities": ("voltmere", "aquavale", "gasfinch", "fibrenook", "gridhollow", "wattbrook"),
        "rent": ("leasemont", "tenantry", "brickarbor", "lofthollis", "keystead", "rentwillow"),
        "payroll": ("wagewell", "payrowan", "stipendia", "salarix", "crewledger", "paystubly"),
        "bank_fees": ("vaultrow", "feecrest", "cointoll", "ledgerlevy", "overdraftia", "wiremint"),
    }
)
LABELS: tuple[str, ...] = tuple(MERCHANT_WORDS)
AMBIGUOUS_WORDS: tuple[str, ...] = ("payment", "transfer", "misc")

_CURRENCY = "USD"
_FIRST_DAY = date(2025, 1, 1)
_DAY_SPAN = 365
_MIN_CENTS = 100
_MAX_CENTS = 500_000
_MAX_WORDS = 3


@dataclass(frozen=True, slots=True)
class SyntheticRow:
    """One synthetic transaction. `amount` is the printed text of an integer number of cents."""

    date: str
    description: str
    amount: str
    currency: str
    category: str


def _draw_row(rng: random.Random, *, ambiguous: bool) -> SyntheticRow:
    if ambiguous:
        description = rng.choice(AMBIGUOUS_WORDS)
        label = rng.choice(LABELS)
    else:
        label = rng.choice(LABELS)
        words = rng.sample(MERCHANT_WORDS[label], 1 + rng.randrange(_MAX_WORDS))
        description = " ".join(words)
        if rng.randrange(2) == 0:
            description = f"{description} #{rng.randrange(1000, 10000)}"
    day = _FIRST_DAY + timedelta(days=rng.randrange(_DAY_SPAN))
    cents = rng.randrange(_MIN_CENTS, _MAX_CENTS)
    return SyntheticRow(
        date=day.isoformat(),
        description=description,
        amount=f"{cents // 100}.{cents % 100:02d}",
        currency=_CURRENCY,
        category=label,
    )


def generate_rows(
    rows: int = DEFAULT_ROWS,
    seed: int = DEFAULT_SEED,
    ambiguous_pct: int = DEFAULT_AMBIGUOUS_PCT,
) -> list[SyntheticRow]:
    """Return `rows` rows, unique on (date, description, amount). A repeated row is redrawn.

    Exactly `rows * ambiguous_pct // 100` rows get an ambiguous description and a random label.
    """
    if rows < 0 or not 0 <= ambiguous_pct <= 100:  # noqa: PLR2004 - 100 percent
        msg = "rows must be 0 or more and ambiguous_pct must be from 0 to 100"
        raise ValueError(msg)
    rng = random.Random(seed)  # noqa: S311 - synthetic data, not cryptography
    ambiguous = frozenset(rng.sample(range(rows), rows * ambiguous_pct // 100))
    seen: set[tuple[str, str, str]] = set()
    result: list[SyntheticRow] = []
    while len(result) < rows:
        row = _draw_row(rng, ambiguous=len(result) in ambiguous)
        key = (row.date, row.description, row.amount)
        if key not in seen:
            seen.add(key)
            result.append(row)
    return result


def render_csv(rows: list[SyntheticRow]) -> bytes:
    """The CSV bytes: the header, one line per row, LF line ends. No value needs quoting."""
    lines = [",".join(HEADER)]
    lines.extend(
        ",".join((row.date, row.description, row.amount, row.currency, row.category))
        for row in rows
    )
    return "".join(f"{line}\n" for line in lines).encode("ascii")
