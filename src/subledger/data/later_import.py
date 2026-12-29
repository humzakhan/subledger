"""`data.import` after the carve (SPEC-006 sections 1.3 to 1.6). A step for a person."""

import os
import shutil
from collections.abc import Mapping
from dataclasses import replace

from subledger.core.errors import ErrorCode, ErrorItem, OpFailure, SubledgerError, WarningItem
from subledger.core.ids import content_id, sha256_bytes
from subledger.core.operation import OpResult
from subledger.core.types import JsonValue
from subledger.data.dataset import (
    DatasetRecord,
    build_manifest,
    quarantine_counts,
    write_dataset_files,
)
from subledger.data.importer import read_caller_source, validate_rows
from subledger.data.lock import project_lock
from subledger.data.models import ImportRequest, ImportResult
from subledger.data.split import partition
from subledger.shapes.enums import Shape
from subledger.storage.project import Project
from subledger.storage.records import SplitKeys
from subledger.taskspec.loader import load_task_file, spec_hash
from subledger.taskspec.models import TaskSpec

__all__ = ["import_rows"]


def _split_after_carve(
    project: Project, spec: TaskSpec, records: list[DatasetRecord]
) -> list[DatasetRecord]:
    """Drop what the frozen split sends to the holdout and put the rest in train or dev.

    The answer depends on the frozen split and the salt, never on what the holdout holds, and no
    per-row answer leaves this function (REQ-006-15).
    """
    store = project.protected()
    frozen = store.holdout_state(spec.name).frozen
    if frozen is None or frozen.spec_hash != spec_hash(spec):
        message = "The task changed since the carve: restore task.yaml."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    method = frozen.split["method"]
    field = spec.split.time_field
    # The store picks the key from the frozen method: the wrong one would let rows of the
    # holdout into training. `spec_hash` above pins `time_field` and `group_by`.
    rows = [
        SplitKeys(
            row_id=r.row_id,
            group_key=r.group_key,
            time=str(r.input[field]) if field is not None and field in r.input else None,
        )
        for r in records
    ]
    excluded = store.filter_excluded(spec.name, rows)
    cutoff = frozen.split["cutoff"]
    kept: list[DatasetRecord] = []
    for record, row, drop in zip(records, rows, excluded, strict=True):
        if drop:
            continue
        if method == "time" and isinstance(cutoff, dict):
            name = "dev" if str(row.time) >= str(cutoff["dev_cut"]) else "train"
        else:
            key = row.row_id if method == "random" else row.group_key
            name = partition(store.bucket(key), spec.split)
        kept.append(replace(record, split=name))
    return kept


def import_rows(
    project: Project, request: ImportRequest, *, environ: Mapping[str, str] | None = None
) -> OpResult[ImportResult]:
    """Add a later file of a locked task as a new dataset of train and dev rows.

    It holds the project for the whole run (REQ-006-22). `environ` defaults to the process
    environment and is read for `SUBLEDGER_AGENT`.
    """
    env = os.environ if environ is None else environ
    if "SUBLEDGER_AGENT" in env:
        message = "An import after the carve is a step for a person."
        raise SubledgerError(ErrorCode.E_APPROVAL_REQUIRED, message)
    path = project.paths().task_dir(request.task) / "task.yaml"
    if not path.is_file():
        raise SubledgerError(ErrorCode.E_TASK_NOT_FOUND, "The task does not exist.")
    spec = load_task_file(path)
    if spec.shape is Shape.MATCH:
        # A new case could hold early records of a sealed holdout case (REQ-006-31).
        message = "A Match task takes one import, the carve. New labels need a new task and carve."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    with project_lock(project):
        project.protected().check_binding(spec.name, privacy_class=spec.privacy.privacy_class.value)
        return _import(project, spec, request)


def _import(project: Project, spec: TaskSpec, request: ImportRequest) -> OpResult[ImportResult]:
    content, table = read_caller_source(request.file, project)
    validated = validate_rows(spec, table, request.mapping)
    kept = _split_after_carve(project, spec, validated.records)
    n_excluded = len(validated.records) - len(kept)
    reasons = quarantine_counts(validated.quarantine)
    warnings: list[tuple[str, str]] = []
    if validated.unmapped:
        warnings.append(("unmapped_columns", f"Columns not used: {', '.join(validated.unmapped)}."))
    if validated.quarantine:
        count = len(validated.quarantine)
        warnings.append(("quarantined_rows", f"{count} rows were quarantined."))
    if n_excluded:
        warnings.append(("excluded_rows", f"{n_excluded} rows were excluded by the split."))
    if request.strict and validated.quarantine:
        item = ErrorItem(
            code=ErrorCode.E_CHECK_FAILED,
            message="Rows failed validation.",
            hint="Fix the rows, or import without strict.",
        )
        raise OpFailure([item], warnings=[WarningItem(code=c, message=m) for c, m in warnings])
    ds_id = content_id(
        "ds",
        {
            "task": spec.name,
            "provenance": request.provenance,
            "rows": [*sorted(record.row_id for record in kept)],
        },
    )
    final = project.paths().dataset_dir(spec.name, ds_id)
    already = final.exists()
    if already:
        warnings.append(("already_imported", "These rows are already a dataset."))
    else:
        partial = final.with_name(final.name + ".partial")
        shutil.rmtree(partial, ignore_errors=True)
        manifest: dict[str, JsonValue] = build_manifest(
            spec,
            ds_id=ds_id,
            provenance=request.provenance,
            source_name=request.file.name,
            source_sha256=sha256_bytes(content),
            mapping=request.mapping,
            n_source_rows=validated.n_source_rows,
            records=kept,
            quarantine=validated.quarantine,
            n_excluded=n_excluded,
        )
        write_dataset_files(partial, kept, validated.quarantine, manifest)
        partial.replace(final)
    result = ImportResult(
        ds_id=ds_id,
        already_imported=already,
        n_source_rows=validated.n_source_rows,
        n_accepted=len(kept),
        n_train=sum(1 for record in kept if record.split == "train"),
        n_dev=sum(1 for record in kept if record.split == "dev"),
        n_holdout=None,
        n_excluded=n_excluded,
        n_quarantined=len(validated.quarantine),
        n_duplicates_dropped=validated.n_duplicates_dropped,
        quarantine_by_reason=reasons,
        holdout_locked=True,
        tier="T1",
        n_missing_labels=0,
    )
    return OpResult[ImportResult](
        data=result, warnings=[WarningItem(code=c, message=m) for c, m in warnings]
    )
