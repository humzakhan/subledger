"""What `pipeline run` does differently for each shape (SPEC-015 sections 1.4 and 1.7).

Classify and Match differ in the recipe ID, the labels, the comparators, how the visible rows
are read, what a job reads and how a rung is measured on dev. `api.pipelines` asks here and is
otherwise the same for both.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from subledger.api.run import require_recipe, task_params
from subledger.backends.local_cpu.match_eval import read_case_rows
from subledger.backends.pairs import PAIR_LABELS
from subledger.backends.rows import read_rows
from subledger.core.fsio import atomic_write_bytes
from subledger.core.ids import canonical_json, sha256_bytes
from subledger.data.models import MaterializedSets
from subledger.pipelines.builtin.train import RERANKER_MODEL
from subledger.pipelines.checker import Pipeline
from subledger.pipelines.types import (
    COMPARATORS,
    MATCH_COMPARATORS,
    PairRow,
    PairRows,
    Record,
    Split,
)
from subledger.scoring.match_rows import match_dev_metrics
from subledger.scoring.metrics import dev_metrics
from subledger.scoring.models import DevMetrics
from subledger.shapes.enums import Shape
from subledger.shapes.match import LINKS_FIELD
from subledger.storage.parquet import parquet_bytes
from subledger.taskspec.models import TaskSpec

__all__ = [
    "ShapeRun",
    "block_backend",
    "job_backend",
    "job_base_model",
    "job_inputs",
    "needs_reranker",
    "read_records",
    "rung_metrics",
    "shape_run",
    "unit_fields",
]

_MATCH_RECIPE: Final = "match/v1"
_LOCAL_CPU: Final = "local-cpu"
_LOCAL_CUDA: Final = "local-cuda"
_RERANKER_METHOD: Final = "pair_reranker"
_RERANKER_BLOCK: Final = "train.pair_reranker"
_PAIR_TEXT_FIELDS: Final = "query,document"
_PAIR_LABEL_FIELD: Final = "match"


@dataclass(frozen=True, slots=True)
class ShapeRun:
    recipe_id: str
    comparators: tuple[str, ...]
    label_field: str
    labels: tuple[str, ...]
    max_accepted_error: str  # a metric, not money


def shape_run(spec: TaskSpec) -> ShapeRun:
    """A shape with no recipe is refused; Match has its own path and `run.start` refuses it."""
    error = str(spec.gate.max_accepted_error)
    if spec.shape is Shape.MATCH:
        return ShapeRun(_MATCH_RECIPE, MATCH_COMPARATORS, LINKS_FIELD, PAIR_LABELS, error)
    _, recipe = require_recipe(spec.shape)
    params = task_params(spec)
    labels = tuple(str(label) for label in json.loads(str(params["labels_json"])))
    return ShapeRun(recipe.recipe_id, COMPARATORS, str(params["label_field"]), labels, error)


def _list(spec: TaskSpec, key: str) -> list[str]:
    value = spec.shape_config[key]
    assert isinstance(value, list)  # noqa: S101 - the task file was validated on load
    return [str(item) for item in value]


def unit_fields(spec: TaskSpec) -> list[str]:
    return _list(spec, "unit_fields") if spec.shape is Shape.MATCH else []


def read_records(
    spec: TaskSpec, plan: ShapeRun, files: Mapping[Split, bytes]
) -> tuple[Record, ...]:
    """The train and dev rows of the content of their files. A Match row is a case, and its label
    is the JSON of its links."""
    if spec.shape is Shape.MATCH:
        return tuple(
            Record(
                case.row_id,
                split,
                case.inputs,
                canonical_json([list(link) for link in case.links]).decode(),
            )
            for split, content in files.items()
            for case in read_case_rows(content)
        )
    return tuple(
        Record(row.row_id, split, row.inputs, row.label)
        for split, content in files.items()
        for row in read_rows(content, plan.label_field, plan.labels)
    )


def job_backend(method: str) -> str:
    return _LOCAL_CUDA if method == _RERANKER_METHOD else _LOCAL_CPU


def block_backend(block: str) -> str:
    """The backend that the jobs of the block `block` run on."""
    return _LOCAL_CUDA if block == _RERANKER_BLOCK else _LOCAL_CPU


def job_base_model(method: str) -> str:
    return RERANKER_MODEL if method == _RERANKER_METHOD else method


def needs_reranker(pipeline: Pipeline) -> bool:
    return any(step.block.descriptor.name == _RERANKER_BLOCK for step in pipeline.steps)


def _write_pairs(path: Path, rows: Sequence[PairRow]) -> str:
    """Write one pair file in the columns of a train or dev file; return its hash."""
    content = parquet_bytes(
        {"row_id": "string", "input_json": "string", "label_json": "string"},
        [
            {
                "row_id": row.row_id,
                "input_json": canonical_json(dict(row.inputs)).decode(),
                "label_json": canonical_json({_PAIR_LABEL_FIELD: row.match}).decode(),
            }
            for row in rows
        ],
        required=True,
    )
    atomic_write_bytes(path, content)
    return sha256_bytes(content)


def job_inputs(  # noqa: PLR0913, PLR0917 - what one job of either shape is made of
    spec: TaskSpec,
    plan: ShapeRun,
    method: str,
    sets: MaterializedSets,
    data: PairRows | None,
    folder: Path,
) -> tuple[dict[str, bool | int | str], MaterializedSets]:
    """The task keys of a job and the files it reads.

    A pair trainer reads the rows of its own ports, written to `folder`: never the case files.
    """
    if spec.shape is not Shape.MATCH:
        return task_params(spec), sets
    if method in MATCH_COMPARATORS:
        keys: dict[str, bool | int | str] = {
            "amount_field": str(spec.shape_config["amount_field"]),
            "date_field": str(spec.shape_config["date_field"]),
            "text_fields": ",".join(_list(spec, "text_fields")),
            "unit_fields": ",".join(unit_fields(spec)),
            "max_accepted_error": plan.max_accepted_error,
        }
        return keys, sets
    assert data is not None  # noqa: S101 - a Match pair trainer passes the rows of its ports
    folder.mkdir(parents=True, exist_ok=True)
    train_path, dev_path = folder / "train.parquet", folder / "dev.parquet"
    pair_sets = sets.model_copy(
        update={
            "train_path": train_path,
            "dev_path": dev_path,
            "n_train": len(data.train),
            "n_dev": len(data.dev),
            "train_sha256": _write_pairs(train_path, data.train),
            "dev_sha256": _write_pairs(dev_path, data.dev),
        }
    )
    keys = {
        "text_fields": _PAIR_TEXT_FIELDS,
        "label_field": _PAIR_LABEL_FIELD,
        "labels_json": canonical_json(list(PAIR_LABELS)).decode(),
        "max_accepted_error": plan.max_accepted_error,
    }
    return keys, pair_sets


def rung_metrics(spec: TaskSpec, rung: str, artifact_dir: Path, dev_path: Path) -> DevMetrics:
    if spec.shape is Shape.MATCH:
        return match_dev_metrics(rung, artifact_dir, dev_path, unit_fields(spec))
    return dev_metrics(rung, artifact_dir, dev_path)
