"""The contract of the planner (SPEC-011 section 1.1)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from subledger.hardware.fit import FitResult
from subledger.hardware.profile import HardwareProfile
from subledger.shapes.descriptors import RungDescriptor

__all__ = [
    "DataProfile",
    "Plan",
    "PlanRung",
    "PlannerRule",
    "Reason",
    "RunSummary",
    "Status",
]

Status = Literal["next", "later", "blocked"]
Reason = Literal[
    "not_implemented",
    "unverified_model",
    "does_not_fit",
    "over_budget",
    "privacy",
    "backend_missing",
    "not_available",
]


class _Frozen(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class DataProfile(_Frozen):
    n_train: int
    n_val: int
    label_counts: dict[str, int]
    provenance: Literal["real", "synthetic", "mixed"]


class RunSummary(_Frozen):
    """The DEV result of one rung of one run. Never built from a holdout report."""

    run_id: str
    rung_order: int
    primary_metric: str
    dev_primary: float
    cost_micro_usd: int
    dev_metrics: dict[str, float] = Field(default_factory=dict[str, float])  # other gate floors


class PlannerRule(_Frozen):
    window: int = Field(default=2, ge=1)
    min_gain: float = 0.01
    plateau_rungs: int = Field(default=2, ge=1)


class PlanRung(_Frozen):
    rung: RungDescriptor
    backend: str | None
    est_quote_micro_usd: int | None
    fit: FitResult | None
    status: Status
    reason: str  # a `Reason` when blocked, else ""


class Plan(_Frozen):
    task: str
    task_spec_hash: str
    hardware: HardwareProfile
    rungs: list[PlanRung]
    next_order: int | None
    plateau_reached: bool
