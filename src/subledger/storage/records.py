"""Records kept in the protected store (SPEC-001 section 1.7)."""

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, StrictInt

from subledger.core.types import JsonValue

__all__ = [
    "CarveRecord",
    "ChampionRecord",
    "Evidence",
    "FrozenControls",
    "HoldoutRow",
    "HoldoutState",
    "ProtectedControls",
    "Provenance",
    "Receipt",
    "SplitKeys",
]

Provenance = Literal["real", "synthetic"]
Evidence = Literal["real", "smoke", "empty"]


class _Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


@dataclass(frozen=True, slots=True)
class SplitKeys:
    """Every value of a later row that a frozen split can key on. The store picks one."""

    row_id: str
    group_key: str
    time: str | None  # the row's `time_field` value, None when the task names no time field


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


class ChampionRecord(_Record):
    """One row of the `champions` table (REQ-007-23)."""

    task: str
    run_id: str
    report_id: str
    spec_hash: str
    promoted_at: str


class Receipt(_Record):
    """What `eval run` binds for a later promotion (REQ-007-39, SPEC-007 section 1.6)."""

    report_id: str
    task: str
    run_id: str
    project_id: str
    holdout_hash: str
    scorer_hash: str
    report_sha256: str
    artifact_sha256: str  # SHA-256 of the serving artifact's manifest.json
    threshold: str | None  # canonical JSON of the decision threshold, None when there is none
