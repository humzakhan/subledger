"""Build throwaway projects, task files and datasets for tests. All data is synthetic."""

import csv
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Final

from subledger.core.ids import content_id
from subledger.core.types import JsonValue
from subledger.data.dataset import DatasetRecord, make_record, write_dataset_files
from subledger.storage.project import Project

__all__ = [
    "DatasetRow",
    "make_project",
    "synthetic_rows",
    "write_csv",
    "write_dataset",
    "write_task",
]

_WORDS: Final = [
    "alder",
    "birch",
    "cedar",
    "dogwood",
    "elm",
    "fir",
    "ginkgo",
    "hazel",
    "ivy",
    "juniper",
    "kapok",
    "larch",
    "maple",
    "nutmeg",
    "oak",
    "pine",
    "quince",
    "rowan",
    "spruce",
    "teak",
    "upas",
    "viburnum",
    "willow",
    "xylia",
    "yew",
    "zelkova",
]


@dataclass(frozen=True, slots=True)
class DatasetRow:
    """One visible row. `split` is `train` or `dev`."""

    split: str
    input: dict[str, JsonValue]
    label: dict[str, JsonValue]


def make_project(tmp_path: Path, *, name: str = "test") -> Project:
    """Create `tmp_path / name` with its protected home at `tmp_path / "protected"`."""
    return Project.init(tmp_path / name, name, protected_home=tmp_path / "protected")


def write_task(  # noqa: PLR0913 - one keyword per setting a test varies
    project: Project,
    name: str = "classify-expense",
    *,
    split: str = "{method: time, train: 70, dev: 15, holdout: 15, time_field: date}",
    min_holdout_rows: int = 5,
    min_units: int = 3,
    privacy_class: str = "local_only",
    labels: Sequence[str] = ("meals", "software", "travel"),
) -> Path:
    """Write a synthetic Classify `task.yaml` and return its path."""
    label_list = ", ".join(labels)
    text = f"""\
spec_version: 1
name: {name}
version: 1
shape: classify
description: Synthetic expense categories for tests.
shape_config:
  label_field: category
  text_fields: [description]
  labels: [{label_list}]
  payee_field: description
input_schema:
  type: object
  additionalProperties: false
  required: [date, description, amount]
  properties:
    date: {{type: string, format: date}}
    description: {{type: string, minLength: 1}}
    amount: {{$ref: "#/$defs/money"}}
output_schema:
  type: object
  additionalProperties: false
  required: [category]
  properties:
    category: {{type: string, enum: [{label_list}]}}
metric:
  primary: macro_f1
  scored_fields: [category]
gate:
  floors: {{macro_f1: 0.5}}
  max_accepted_error: 0.1
  min_holdout_rows: {min_holdout_rows}
  min_units: {min_units}
split: {split}
privacy: {{class: {privacy_class}}}
"""
    path = project.paths().task_dir(name) / "task.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def synthetic_rows(
    n: int, *, labels: Sequence[str] = ("meals", "software", "travel")
) -> list[dict[str, str]]:
    """Return `n` fictional rows, one day apart, with `n` up to 26 distinct payees."""
    start = date(2026, 1, 1)
    return [
        {
            "date": (start + timedelta(days=i)).isoformat(),
            "description": f"{_WORDS[i % len(_WORDS)]} shop #{i}",
            "amount": f"{i + 1}.25",
            "currency": "USD",
            "category": labels[i % len(labels)],
        }
        for i in range(n)
    ]


def write_csv(path: Path, rows: Sequence[dict[str, str]]) -> Path:
    """Write rows with a header. The columns are those of the first row."""
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return path


def write_dataset(project: Project, task: str, rows: Sequence[DatasetRow]) -> str:
    """Write a dataset version from visible rows and return its `ds_id`."""
    records: list[DatasetRecord] = [
        make_record(row.input, row.label, split=row.split, group_by=(), source_row=number)
        for number, row in enumerate(rows, start=1)
    ]
    ds_id = content_id(
        "ds",
        {"task": task, "provenance": "synthetic", "rows": [*sorted(r.row_id for r in records)]},
    )
    write_dataset_files(project.paths().dataset_dir(task, ds_id), records, [], {"ds_id": ds_id})
    return ds_id
