"""`data.readiness`: aggregates of the visible rows of a task (SPEC-016 section 1.12)."""

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue

from subledger.api.context import bound_controls, isolation_tier, load_task, open_project
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.operation import OpResult
from subledger.core.privacy import PrivacyClass
from subledger.data.materialize import select_rows, selected_rows
from subledger.replay.readiness import Readiness, ReadinessRow, describe, published
from subledger.replay.windows import WindowSettings
from subledger.scoring.report import scorer_hash
from subledger.shapes.configs import strings
from subledger.shapes.enums import Shape
from subledger.storage.project import Project

__all__ = ["DataReadinessRequest", "DatasetReadiness", "data_readiness"]


class DataReadinessRequest(BaseModel):
    """`data.readiness` input. With no dataset, every dataset of the task is read."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    project: Path | None = None
    task: str
    dataset: list[str] = Field(default_factory=list[str])
    tune_months: int = Field(default=2, ge=1)
    min_test: int = Field(default=50, ge=1)


class DatasetReadiness(Readiness):
    task: str
    dataset_ids: list[str]
    n_conflicts_dropped: int | None
    category_names: list[str] | None  # None for a `local_only` task
    provenance: str  # real, synthetic, mixed or unknown
    source_completeness: str  # not recorded by the project
    month_reuse: str  # not recorded by the project
    isolation_tier: str
    scorer_hash: str


def _dataset_ids(project: Project, task: str) -> list[str]:
    folder = project.root / "data" / task
    return sorted(path.parent.name for path in folder.glob("ds_*/rows.parquet"))


def _provenance(project: Project, task: str, dataset_ids: tuple[str, ...]) -> str:
    found: set[str] = set()
    for ds_id in dataset_ids:
        path = project.paths().dataset_dir(task, ds_id) / "manifest.json"
        try:
            value: JsonValue = json.loads(path.read_bytes()).get("provenance")
        except (OSError, ValueError, AttributeError):
            value = None
        found.add(value if value in ("real", "synthetic") else "unknown")
    if "unknown" in found:
        return "unknown"
    return found.pop() if len(found) == 1 else "mixed"


def data_readiness(request: DataReadinessRequest) -> OpResult[BaseModel]:
    """Read the train and dev rows of the task. Writes nothing."""
    project = open_project(request.project)
    spec = load_task(project, request.task)
    if spec.shape is not Shape.CLASSIFY:
        message = "data readiness is not built for this shape."
        raise SubledgerError(ErrorCode.E_SHAPE_NOT_IMPLEMENTED, message)
    dataset_ids = request.dataset or _dataset_ids(project, spec.name)
    bound_controls(project, spec, dataset_ids)
    selection = select_rows(project, spec.name, dataset_ids)
    stored = selected_rows(project, selection)
    properties = spec.input_schema.get("properties")
    fields = sorted(properties) if isinstance(properties, dict) else []
    categories = strings(spec.shape_config["labels"]) or []
    label_field = str(spec.shape_config["label_field"])
    time_field = spec.split.time_field if spec.split.method == "time" else None
    rows: list[ReadinessRow] = []
    parts: tuple[tuple[Literal["train", "dev"], tuple[str, ...]], ...] = (
        ("train", selection.train_ids),
        ("dev", selection.dev_ids),
    )
    for split, row_ids in parts:
        for row_id in row_ids:
            inputs: dict[str, JsonValue] = json.loads(stored[row_id]["input_json"])
            labels: dict[str, JsonValue] = json.loads(stored[row_id]["label_json"])
            day = inputs.get(time_field) if time_field else None
            rows.append(
                ReadinessRow(
                    split=split,
                    day=None if day is None else str(day),
                    category=str(labels.get(label_field)),
                    missing=tuple(name for name in fields if inputs.get(name) in (None, "")),
                )
            )
    counts = describe(
        rows,
        fields=fields,
        categories=categories,
        chronological=time_field is not None,
        settings=WindowSettings(tune_months=request.tune_months, min_test=request.min_test),
    )
    private = spec.privacy.privacy_class is PrivacyClass.LOCAL_ONLY
    return OpResult[BaseModel](
        data=DatasetReadiness(
            **counts.model_dump(),
            task=spec.name,
            dataset_ids=list(selection.dataset_ids),
            n_conflicts_dropped=published(selection.n_conflicts_dropped),
            category_names=None if private else categories,
            provenance=_provenance(project, spec.name, selection.dataset_ids),
            source_completeness="unknown",
            month_reuse="unknown",
            isolation_tier=isolation_tier(project, spec.name),
            scorer_hash=scorer_hash(),
        )
    )
