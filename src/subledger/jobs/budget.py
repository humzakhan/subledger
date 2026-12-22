"""Budget reservation arithmetic (SPEC-008 section 1.3, REQ-008-04).

Integer micro-USD only. The ledger and the caps are M1.
"""

from typing import Final

from subledger.core.errors import ErrorCode, SubledgerError

__all__ = ["RESERVE_BUFFER_MIN_PCT", "reserve_amount"]

RESERVE_BUFFER_MIN_PCT: Final = 30


def reserve_amount(quote_micro_usd: int, buffer_pct: int = RESERVE_BUFFER_MIN_PCT) -> int:
    """Return the quote plus the buffer, rounded up: `ceil(quote * (100 + buffer_pct) / 100)`.

    The buffer can be raised but never lowered below 30 percent.
    """
    if quote_micro_usd < 0:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Quote must not be negative.")
    if buffer_pct < RESERVE_BUFFER_MIN_PCT:
        raise SubledgerError(
            ErrorCode.E_VALIDATION,
            f"Buffer must be at least {RESERVE_BUFFER_MIN_PCT} percent.",
        )
    return (quote_micro_usd * (100 + buffer_pct) + 99) // 100
