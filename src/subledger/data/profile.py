"""`data.profile`: aggregates of a dataset, or of a source file before the carve (REQ-006-27)."""

import json
from collections import Counter
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.data.importer import check_float_money, read_caller_source
from subledger.data.mapping import check_mapping, default_mapping
from subledger.data.materialize import select_rows, selected_rows
from subledger.data.models import ImportMapping
from subledger.shapes.enums import Shape
from subledger.storage.project import Project
from subledger.storage.records import Provenance
from subledger.taskspec.loader import load_task_file
from subledger.taskspec.models import TaskSpec

__all__ = ["DatasetProfile", "SourceProfile", "profile_dataset", "profile_source"]

Balance = Literal["balanced", "skewed", "very_skewed"]
_MIN_CLASSES = 2
_SKEWED = 3  # largest class over smallest, from which the file is not balanced
_VERY_SKEWED = 10


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class DatasetProfile(_Model):
    n_rows_visible: int
    n_train: int
    n_dev: int
    n_holdout: int  # a total, never per class
    label_counts: dict[str, int]  # train and dev rows only (REQ-006-20)
    quarantine_by_reason: dict[str, int]
    provenance: Provenance


class SourceProfile(_Model):
    """A file before the carve: no class name, per-class count or row value."""

    n_rows: int
    fields: list[str]
    empty_counts: dict[str, int]
    label_coverage_bp: int
    n_classes: int
    balance: Balance


def _balance(counts: list[int]) -> Balance:
    """A file with fewer than two classes is as skewed as a file can be."""
    if len(counts) < _MIN_CLASSES or max(counts) >= _VERY_SKEWED * min(counts):
        return "very_skewed"
    return "skewed" if max(counts) >= _SKEWED * min(counts) else "balanced"


def _require_labels(spec: TaskSpec) -> None:
    """A profile counts classes, and a Match task has none."""
    if spec.shape is not Shape.CLASSIFY:
        message = "data profile is not built for this shape."
        raise SubledgerError(ErrorCode.E_SHAPE_NOT_IMPLEMENTED, message)


def profile_dataset(project: Project, task: str, dataset_id: str) -> DatasetProfile:
    """Count the visible rows of one dataset, applied corrections included."""
    selection = select_rows(project, task, [dataset_id])
    rows = selected_rows(project, selection)
    spec = load_task_file(project.paths().task_dir(task) / "task.yaml")
    _require_labels(spec)
    label_field = str(spec.shape_config["label_field"])
    labels = [
        str(json.loads(rows[row_id]["label_json"]).get(label_field))
        for row_id in (*selection.train_ids, *selection.dev_ids)
    ]
    folder = project.paths().dataset_dir(task, dataset_id)
    manifest = json.loads((folder / "manifest.json").read_bytes())
    return DatasetProfile(
        n_rows_visible=len(labels),
        n_train=len(selection.train_ids),
        n_dev=len(selection.dev_ids),
        n_holdout=project.protected().holdout_state(task).n_rows,
        label_counts=dict(sorted(Counter(labels).items())),
        quarantine_by_reason=manifest["quarantine_by_reason"],
        provenance=manifest["provenance"],
    )


def profile_source(
    project: Project, spec: TaskSpec, path: Path, mapping: ImportMapping | None = None
) -> SourceProfile:
    """Aggregate a source file. It reads the file only: nothing of the project's datasets."""
    _require_labels(spec)
    _content, table = read_caller_source(path, project)
    chosen = mapping or default_mapping(spec.input_schema, spec.output_schema)
    check_mapping(chosen, spec.input_schema, table.columns)
    check_float_money(table, chosen)
    empty = {
        column: sum(1 for row in table.rows if row[column] is None or row[column] == "")
        for column in table.columns
    }
    label_column = chosen.labels[str(spec.shape_config["label_field"])]
    labels = [str(row[label_column]) for row in table.rows if row[label_column] not in (None, "")]
    counts = list(Counter(labels).values())
    n_rows = len(table.rows)
    return SourceProfile(
        n_rows=n_rows,
        fields=table.columns,
        empty_counts=empty,
        label_coverage_bp=0 if n_rows == 0 else (len(labels) * 10000 + n_rows // 2) // n_rows,
        n_classes=len(counts),
        balance=_balance(counts),
    )
