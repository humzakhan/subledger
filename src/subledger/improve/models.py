"""What the target check returns (SPEC-018 section 1.2). Counts, rates and fixed text only."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue

__all__ = ["Improve", "NextOption", "State", "Symptom", "TargetCheck"]

State = Literal["meets_target", "below_target", "too_few_rows"]


class _Frozen(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class TargetCheck(_Frozen):
    name: str  # a floor metric, "coverage", "baseline_margin" or "units"
    required: float
    observed: float
    basis: Literal["lower_bound", "value"]
    met: bool


class Symptom(_Frozen):
    id: str
    measured: dict[str, int | float | str]  # a count of 1 to 4 is the text "fewer than 5"
    rows_at_stake: int
    options: list[str]


class NextOption(_Frozen):
    id: str
    summary: str  # fixed text of the menu, never data
    who: Literal["agent", "person"]
    status: Literal["available", "needs_person", "not_built", "blocked", "tried"]
    reason: str
    cost: Literal["minutes_cpu", "minutes_gpu", "person_time"]
    call: dict[str, JsonValue] | None  # {"operation": ..., "arguments": {...}} when available


class Improve(_Frozen):
    state: State
    checks: list[TargetCheck]
    symptoms: list[Symptom] = Field(max_length=5)
    options: list[NextOption] = Field(max_length=5)
    next: str  # one fixed sentence
