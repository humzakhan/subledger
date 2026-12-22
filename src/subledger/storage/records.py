"""Records kept in the protected store (SPEC-001 section 1.7)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, StrictInt

from subledger.core.types import JsonValue

__all__ = [
    "CarveRecord",
    "Evidence",
    "FrozenControls",
    "HoldoutRow",
    "HoldoutState",
    "ProtectedControls",
    "Provenance",
]

Provenance = Literal["real", "synthetic"]
Evidence = Literal["real", "smoke", "empty"]


class _Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class HoldoutRow(_Record):
    """One labelled holdout row. It never leaves the protected store except to the scorer."""

    row_id: str
    input_hash: str
    group_key: str
    input: dict[str, JsonValue]
    label: dict[str, JsonValue]
    provenance: Provenance


class FrozenControls(_Record):
    """The controls and the carve binding copied at lock (REQ-001-32)."""

    gate: dict[str, JsonValue]
    metric: dict[str, JsonValue]
    split: dict[str, JsonValue]  # {method, train, dev, holdout, cutoff, group_by}
    spec_hash: str
    scorer_hash: str
    project_id: str
    task: str
    privacy_class: str
    dataset_id: str


class HoldoutState(_Record):
    """What a caller may know about a holdout without reading its rows."""

    task: str
    locked: bool
    n_rows: int
    holdout_hash: str | None  # content_id("hh", sorted row_ids)
    evidence: Evidence
    locked_at: str | None
    frozen: FrozenControls | None
    carve_state: Literal["none", "pending", "complete"]


class ProtectedControls(_Record):
    """Budget, evaluation quota and report cell size. Set by `project init` only."""

    budget_total_micro_usd: StrictInt = 0
    holdout_eval_quota: StrictInt = 20
    min_cell_size: StrictInt = 10


class CarveRecord(_Record):
    """One row of the `carves` table (REQ-006-23, REQ-006-25)."""

    task: str
    state: Literal["pending", "complete"]
    source_name: str
    source_sha256: str
    ds_id: str
    started_at: str
