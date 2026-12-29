"""`data.correct` and the applied corrections (SPEC-006 section 1.7, REQ-006-26).

Whether a correction is applied follows from the visible rows alone. Nothing here opens the
protected store. A corrected row keeps the split of its source row, and the post-lock exclusion
rule (REQ-006-15) is not applied to it again. Under a `random` split the key is the row id,
which changes with the label, so that rule could answer differently for the corrected copy.
"""

import json
import os
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import BinaryIO, Final, Literal

import duckdb
from pydantic import BaseModel, ConfigDict, ValidationError

from subledger.checks.base import CheckStatus, Target
from subledger.checks.runner import CheckItem, run_checks
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import canonical_json, content_id, random_id
from subledger.core.types import JsonValue
from subledger.data.lock import project_lock
from subledger.shapes.enums import Shape
from subledger.storage.project import Project
from subledger.storage.records import Provenance
from subledger.taskspec.loader import load_task_file
from subledger.taskspec.models import TaskSpec

__all__ = ["Correction", "CorrectionResult", "correct", "read_corrections"]

_APPLIED = "corrections.jsonl"
# DuckDB reads a path as a glob pattern, even when a folder has that exact name.
_GLOB_ESCAPES: Final = str.maketrans({"[": "[[]", "*": "[*]", "?": "[?]"})
_QUEUE = "correction_queue.jsonl"


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class CorrectionResult(_Model):
    """The same for an applied and a queued correction."""

    task: str
    row_id: str
    status: Literal["received"] = "received"


class Correction(_Model):
    """One applied correction: the row that supersedes `source_row_id`."""

    correction_id: str
    corrected_at: str
    source_row_id: str
    provenance: Provenance  # of the source row
    row_id: str
    input_json: str
    label_json: str
    input_hash: str
    label_hash: str


def _changed() -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, "dataset_changed: a correction file differs.")


def read_corrections(project: Project, task: str) -> list[Correction]:
    """The applied corrections of a task, oldest first: by time, then by correction ID.

    A last line with no line end is an append that is under way or was cut off: it is not read.
    """
    path = project.root / "data" / task / _APPLIED
    if not path.is_file():
        return []
    content = path.read_bytes()
    lines = content[: content.rfind(b"\n") + 1].splitlines()
    try:
        found = [Correction.model_validate_json(line) for line in lines]
        for item in found:
            input_hash = content_id("in", json.loads(item.input_json))
            label_hash = content_id("lb", json.loads(item.label_json))
            row_id = content_id("row", {"i": input_hash, "l": label_hash})
            if (row_id, input_hash, label_hash) != (item.row_id, item.input_hash, item.label_hash):
                raise _changed()
    except (ValidationError, json.JSONDecodeError) as err:
        raise _changed() from err
    return sorted(found, key=lambda item: (item.corrected_at, item.correction_id))


def _has_float_amount(value: JsonValue) -> bool:
    if isinstance(value, dict):
        if isinstance(value.get("amount_minor"), float):
            return True
        return any(_has_float_amount(child) for child in value.values())
    return isinstance(value, list) and any(_has_float_amount(child) for child in value)


def _check_output(spec: TaskSpec, output: dict[str, JsonValue]) -> None:
    """Validate `correct_output` before any row is looked at."""
    if _has_float_amount(output):
        message = "An amount_minor must be an integer of minor units, never a float."
        raise SubledgerError(ErrorCode.E_MONEY_FLOAT, message)
    item = CheckItem(row_ref="correction", input={}, value=output)
    rows, _ = run_checks(spec, Target.LABEL, [item], {})
    failed = [r for r in rows[0].results if r.status is CheckStatus.FAIL]
    if failed:
        where = failed[0].field or "/"
        message = f"correct_output does not fit the task: {failed[0].code} at {where}."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)


def _dataset_row(project: Project, task: str, row_id: str) -> tuple[str, Path] | None:
    """The `input_json` and dataset folder of a visible train or dev row. Only that row is read."""
    found = (project.root / "data" / task).glob("ds_*/rows.parquet")
    files = [path for path in sorted(found) if not path.parent.suffix]  # no .partial folder
    paths = [str(path).translate(_GLOB_ESCAPES) for path in files]
    if not paths:
        return None
    con = duckdb.connect()
    try:
        row = con.execute(
            "SELECT input_json, filename FROM read_parquet(?, filename = true) "
            "WHERE row_id = ? AND split IN ('train', 'dev') ORDER BY filename LIMIT 1",
            [paths, row_id],
        ).fetchone()
    except duckdb.Error as err:
        raise _changed() from err
    finally:
        con.close()
    return None if row is None else (str(row[0]), Path(str(row[1])).parent)


def _visible_source(project: Project, task: str, row_id: str) -> tuple[str, str, Provenance] | None:
    """The `(row id, input_json, provenance)` that a correction of `row_id` supersedes.

    `None` when the caller cannot see a train or dev row with that ID.
    """
    stored = _dataset_row(project, task, row_id)
    if stored is not None:
        input_json, folder = stored
        manifest = json.loads((folder / "manifest.json").read_bytes())
        return row_id, input_json, manifest["provenance"]
    for item in read_corrections(project, task):
        if item.row_id == row_id:  # a correction of a correction
            return item.source_row_id, item.input_json, item.provenance
    return None


def _whole_lines(handle: BinaryIO, size: int) -> int:
    """The bytes up to and with the last line end, read back from the end. 0 with no line end."""
    while size:
        start = max(0, size - 4096)
        handle.seek(start)
        found = handle.read(size - start).rfind(b"\n")
        if found >= 0:
            return start + found + 1
        size = start
    return 0


def _append(project: Project, task: str, name: str, line: bytes) -> None:
    """Add one line. The caller holds the project lock.

    A last line with no line end is cut first, so that a torn append does not spoil the next one.
    """
    path = project.root / "data" / task / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as handle:  # every write goes to the end
        size = handle.seek(0, os.SEEK_END)
        if size:
            handle.seek(size - 1)
            if handle.read(1) != b"\n":
                handle.truncate(_whole_lines(handle, size))
        handle.write(line + b"\n")
        handle.flush()
        os.fsync(handle.fileno())


def correct(
    project: Project,
    task: str,
    row_id: str,
    correct_output: dict[str, JsonValue],
    *,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> CorrectionResult:
    """Apply a correction of a visible row, or queue it for a person. The answer is the same."""
    path = project.paths().task_dir(task) / "task.yaml"
    if not path.is_file():
        raise SubledgerError(ErrorCode.E_TASK_NOT_FOUND, "The task does not exist.")
    spec = load_task_file(path)
    if spec.shape is Shape.MATCH:  # no check yet says that the links fit the case
        message = "data correct is not built for Match."
        raise SubledgerError(ErrorCode.E_SHAPE_NOT_IMPLEMENTED, message)
    _check_output(spec, correct_output)
    with project_lock(project):
        source = _visible_source(project, task, row_id)
        if source is None:
            sent: dict[str, JsonValue] = {"row_id": row_id, "correct_output": correct_output}
            _append(project, task, _QUEUE, canonical_json(sent))
        else:
            source_row_id, input_json, provenance = source
            input_hash = content_id("in", json.loads(input_json))
            label_hash = content_id("lb", correct_output)
            applied = Correction(
                correction_id=random_id("cor"),
                corrected_at=clock().astimezone(UTC).isoformat(timespec="microseconds"),
                source_row_id=source_row_id,
                provenance=provenance,
                row_id=content_id("row", {"i": input_hash, "l": label_hash}),
                input_json=input_json,
                label_json=canonical_json(correct_output).decode("utf-8"),
                input_hash=input_hash,
                label_hash=label_hash,
            )
            _append(project, task, _APPLIED, canonical_json(applied.model_dump(mode="json")))
    return CorrectionResult(task=task, row_id=row_id)
