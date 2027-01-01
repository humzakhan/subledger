"""What the target check returns (SPEC-018 section 1.2). Counts, rates and fixed text only."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue

__all__ = ["Improve", "NextOption", "ReplayEvidence", "State", "Symptom", "TargetCheck"]

# The last two are the states of a replay (SPEC-018 section 1.6): neither is a target claim.
State = Literal["meets_target", "below_target", "too_few_rows", "development_only", "cannot_tell"]


def _unset(value: object) -> bool:
    """Leave out what a normal run does not have, so that its result keeps its fields."""
    return value is None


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
    stop: str | None = Field(default=None, exclude_if=_unset)  # fixed text of a replay item
    guide: str | None = Field(default=None, exclude_if=_unset)  # a fixed document path


class NextOption(_Frozen):
    id: str
    summary: str  # fixed text of the menu, never data
    who: Literal["agent", "person"]
    status: Literal["available", "needs_person", "not_built", "blocked", "tried"]
    reason: str
    cost: Literal["minutes_cpu", "minutes_gpu", "person_time"]
    call: dict[str, JsonValue] | None  # {"operation": ..., "arguments": {...}} when available


class ReplayEvidence(_Frozen):
    """Where the counts of replay advice come from (SPEC-018 section 1.6)."""

    run_id: str  # the report is `replay show --run` of this id
    entry: str
    n_months: int
    n_seeds: int
    n_settings_tried: int
    current_isolation_tier: str  # at the time of the advice
    current_scorer_hash: str
    replay_isolation_tier: Literal["unavailable"] = "unavailable"  # the report records neither
    replay_scorer_hash: Literal["unavailable"] = "unavailable"
    withheld: list[str]  # tables with a small count


class Improve(_Frozen):
    state: State
    checks: list[TargetCheck]
    symptoms: list[Symptom] = Field(max_length=5)
    options: list[NextOption] = Field(max_length=5)
    next: str  # fixed text
    replay: ReplayEvidence | None = Field(default=None, exclude_if=_unset)
