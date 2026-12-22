"""Shared type aliases and the UTC timestamp helper (SPEC-002 section 1.1)."""

import re
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated

from pydantic import JsonValue, StringConstraints

__all__ = ["UTC_TIMESTAMP_PATTERN", "JsonValue", "UtcTimestamp", "utc_now_iso"]

UTC_TIMESTAMP_PATTERN = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{3})?Z$"
_UTC_TIMESTAMP_RE = re.compile(UTC_TIMESTAMP_PATTERN)

UtcTimestamp = Annotated[str, StringConstraints(pattern=UTC_TIMESTAMP_PATTERN)]


def utc_now_iso(clock: Callable[[], datetime]) -> str:
    """Return the time from `clock` as a UTC string with millisecond precision.

    The clock is a parameter so no code reads the system time deep inside logic.
    The clock must return a timezone-aware value.
    """
    moment = clock()
    if moment.tzinfo is None:
        msg = "clock must return a timezone-aware datetime"
        raise ValueError(msg)
    utc = moment.astimezone(UTC)
    text = f"{utc:%Y-%m-%dT%H:%M:%S}.{utc.microsecond // 1000:03d}Z"
    if _UTC_TIMESTAMP_RE.fullmatch(text) is None:  # pragma: no cover - format is fixed above
        raise ValueError(text)
    return text
