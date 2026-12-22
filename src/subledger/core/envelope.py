"""The result envelope that every operation returns (SPEC-002 section 1.2)."""

import re
from typing import Self

from pydantic import BaseModel, ConfigDict, JsonValue, field_validator, model_validator

from subledger.core.errors import ErrorItem, WarningItem

__all__ = ["Envelope", "ErrorItem", "WarningItem"]

_COST_USD_RE = re.compile(r"[0-9]+\.[0-9]{6}")


class Envelope(BaseModel):
    """`ok` is true if and only if `errors` is empty. Warnings are allowed either way."""

    model_config = ConfigDict(extra="forbid")

    ok: bool
    data: JsonValue | None
    warnings: list[WarningItem]
    errors: list[ErrorItem]
    run_id: str | None
    job_id: str | None
    cost_usd: str | None  # decimal string with exactly 6 places, for example "0.012300"

    @field_validator("cost_usd")
    @classmethod
    def _cost_has_six_places(cls, value: str | None) -> str | None:
        if value is not None and _COST_USD_RE.fullmatch(value) is None:
            msg = "cost_usd must be a decimal string with exactly 6 places"
            raise ValueError(msg)
        return value

    @model_validator(mode="after")
    def _ok_matches_errors(self) -> Self:
        if self.ok != (not self.errors):
            msg = "ok must be true if and only if errors is empty"
            raise ValueError(msg)
        return self

    def to_json_line(self) -> str:
        """Return compact JSON in field order, UTF-8, ending in one newline."""
        return self.model_dump_json() + "\n"
