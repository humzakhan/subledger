"""Money as integer minor units, and integer micro-USD (SPEC-002 section 1.6, ADR-004).

Everything here is integer arithmetic. There is no binary floating point in this module.
"""

import json
import re
from importlib import resources
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, StrictInt, field_validator

from subledger.core.errors import ErrorCode, SubledgerError

__all__ = [
    "CURRENCY_EXPONENTS",
    "Money",
    "format_amount",
    "format_usd_micro",
    "parse_amount",
    "parse_usd_micro",
]

_MICRO_PER_USD: Final = 1_000_000
_USD_MICRO_DIGITS: Final = 6


def _load_exponents() -> dict[str, int]:
    text = resources.files("subledger.core").joinpath("iso4217.json").read_text(encoding="utf-8")
    raw = json.loads(text)
    return {code: exponent for code, exponent in raw.items() if not code.startswith("_")}


CURRENCY_EXPONENTS: Final[dict[str, int]] = _load_exponents()


def _exponent(currency: str) -> int:
    exponent = CURRENCY_EXPONENTS.get(currency)
    if exponent is None:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Currency code is not an ISO 4217 code.")
    return exponent


class Money(BaseModel):
    """An amount in minor units with its ISO 4217 currency code."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    amount_minor: StrictInt  # bool is rejected; so are float, str and Decimal
    currency: str  # key of CURRENCY_EXPONENTS

    @field_validator("currency")
    @classmethod
    def _currency_is_known(cls, value: str) -> str:
        if value not in CURRENCY_EXPONENTS:
            msg = "currency is not an ISO 4217 code"
            raise ValueError(msg)
        return value


def _number_pattern(decimal: str) -> re.Pattern[str]:
    group = r"\." if decimal == "," else ","
    point = "," if decimal == "," else r"\."
    return re.compile(
        rf"(?P<whole>[0-9]{{1,3}}(?:{group}[0-9]{{3}})+|[0-9]+)(?:{point}(?P<frac>[0-9]+))?"
    )


_PATTERNS: Final = {".": _number_pattern("."), ",": _number_pattern(",")}


def _parse_scaled(text: str, exponent: int, decimal: Literal[".", ","]) -> int:
    """Parse `text` into an integer scaled by 10**exponent. It never rounds."""
    invalid = SubledgerError(ErrorCode.E_VALIDATION, "Amount is not a valid number.")
    body = text.strip()
    negative = False
    if body.startswith("(") and body.endswith(")"):
        negative = True
        body = body[1:-1].strip()
    elif body[:1] in {"-", "+"}:
        negative = body[0] == "-"
        body = body[1:].strip()
    match = _PATTERNS[decimal].fullmatch(body)
    if match is None:
        raise invalid
    whole = re.sub(r"[.,]", "", match.group("whole"))
    fraction = match.group("frac") or ""
    if len(fraction) > exponent:
        raise SubledgerError(
            ErrorCode.E_VALIDATION, "Amount has more decimal places than the currency allows."
        )
    scaled = int(whole) * 10**exponent + int(fraction.ljust(exponent, "0") or "0")
    return -scaled if negative else scaled


def parse_amount(text: str, currency: str, *, decimal: Literal[".", ","] = ".") -> int:
    """Parse an amount string into integer minor units of `currency`."""
    return _parse_scaled(text, _exponent(currency), decimal)


def format_amount(amount_minor: int, currency: str) -> str:
    """Format minor units with exactly the currency's exponent digits, no grouping."""
    exponent = _exponent(currency)
    sign = "-" if amount_minor < 0 else ""
    whole, fraction = divmod(abs(amount_minor), 10**exponent)
    if exponent == 0:
        return f"{sign}{whole}"
    return f"{sign}{whole}.{fraction:0{exponent}d}"


def _is_inexact(value: object) -> bool:
    return isinstance(value, float)


def _is_bool(value: object) -> bool:
    return isinstance(value, bool)


def parse_usd_micro(value: int | str) -> int:
    """Return micro-USD. A string such as "5.00" or an int of whole USD is accepted."""
    if _is_inexact(value):
        raise SubledgerError(
            ErrorCode.E_MONEY_FLOAT, "A floating point number was given where USD is required."
        )
    if _is_bool(value):
        raise SubledgerError(ErrorCode.E_VALIDATION, "Amount is not a valid number.")
    if isinstance(value, int):
        return value * _MICRO_PER_USD
    return _parse_scaled(value, _USD_MICRO_DIGITS, ".")


def format_usd_micro(micro: int) -> str:
    """Format micro-USD as a decimal string with exactly 6 fractional digits."""
    sign = "-" if micro < 0 else ""
    whole, fraction = divmod(abs(micro), _MICRO_PER_USD)
    return f"{sign}{whole}.{fraction:0{_USD_MICRO_DIGITS}d}"
