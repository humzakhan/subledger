"""The staged, resumable `data carve` (SPEC-006 section 1.6)."""

import os
import shutil
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Final, Literal

from subledger.core.errors import ErrorCode, SubledgerError, WarningItem
from subledger.core.ids import content_id, sha256_file
from subledger.core.operation import OpResult
from subledger.core.types import JsonValue
from subledger.data.dataset import DatasetRecord, write_dataset_files
from subledger.data.importer import Validated, read_source, validate_rows
from subledger.data.models import CarveRequest, ImportMapping, ImportResult
from subledger.data.split import partition, time_cutoffs
from subledger.shapes.classify import payee_key
from subledger.storage.project import Project
from subledger.storage.records import FrozenControls, HoldoutRow, Provenance
from subledger.taskspec.loader import load_task_file, spec_hash
from subledger.taskspec.models import TaskSpec

__all__ = ["CarveStep", "carve"]

# Reported to `checkpoint` after each step, so a test can stop a carve there.
_MIN_LABELS: Final = 2
CarveStep = Literal["recorded", "staged", "sealed", "deleted", "moved"]


@dataclass(frozen=True, slots=True)
class _Prepared:
    """A validated and split file. Nothing has been written."""

    ds_id: str
    provenance: Provenance
    records: list[DatasetRecord]  # every accepted row, with its split
    validated: Validated
    cutoff: dict[str, JsonValue] | None
    n_missing_labels: int
    mapping: ImportMapping | None

    def of(self, *splits: str) -> list[DatasetRecord]:
        return [record for record in self.records if record.split in splits]


def _invalid(message: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, message)


@dataclass(frozen=True, slots=True)
class _Plan:
    """What the steps after the pending record work from."""

    prepared: _Prepared
    source: Path
    digest: str


def _mismatch() -> SubledgerError:
    return _invalid("source_digest_mismatch: the source file changed since the carve began.")


def _load_spec(project: Project, task: str) -> TaskSpec:
    path = project.paths().task_dir(task) / "task.yaml"
    if not path.is_file():
        raise SubledgerError(ErrorCode.E_TASK_NOT_FOUND, "The task does not exist.")
    return load_task_file(path)


def _assign(
    project: Project, spec: TaskSpec, records: list[DatasetRecord]
) -> tuple[list[DatasetRecord], dict[str, JsonValue] | None]:
    split = spec.split
    if split.method != "time":
        store = project.protected()
        key_name = "group_key" if split.method == "group" else "row_id"
        return [
            replace(r, split=partition(store.bucket(getattr(r, key_name)), split)) for r in records
        ], None
    if not records:
        return [], None
    field = split.time_field or ""
    holdout_cut, dev_cut = time_cutoffs(sorted(str(r.input[field]) for r in records), split)

    def name(value: str) -> str:
        if value >= holdout_cut:
            return "holdout"
        return "dev" if value >= dev_cut else "train"

    assigned = [replace(r, split=name(str(r.input[field]))) for r in records]
    return assigned, {"dev_cut": dev_cut, "holdout_cut": holdout_cut}


def _too_small(code: str, detail: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_HOLDOUT_TOO_SMALL, f"{code}: {detail}")


def _check_usable(spec: TaskSpec, records: list[DatasetRecord]) -> int:
    """Apply the usable-partition rules (F-03-13). Return `n_missing_labels`."""
    parts = {name: [r for r in records if r.split == name] for name in ("train", "dev", "holdout")}
    if not all(parts.values()):
        raise _too_small("partition_empty", "train, dev and holdout must each hold rows.")
    if len(parts["holdout"]) < spec.gate.min_holdout_rows:
        raise _too_small("holdout_too_small", "the holdout is below gate.min_holdout_rows.")
    label_field = str(spec.shape_config["label_field"])
    seen = {name: {str(r.label.get(label_field)) for r in rows} for name, rows in parts.items()}
    if len(seen["train"]) < _MIN_LABELS:
        raise _too_small("class_support_train", "train holds fewer than 2 labels.")
    if len(seen["holdout"]) < _MIN_LABELS:
        raise _too_small("class_support_holdout", "the holdout holds fewer than 2 labels.")
    payee_field = str(spec.shape_config["payee_field"])
    units = {payee_key(str(r.input.get(payee_field, ""))) for r in parts["holdout"]}
    if len(units) < spec.gate.min_units:
        raise _too_small("units_too_few", "the holdout holds fewer payees than gate.min_units.")
    labels = spec.shape_config.get("labels")
    if not isinstance(labels, list):
        return 0
    return sum(1 for label in labels if str(label) not in seen["holdout"])


def _prepare(
    project: Project,
    spec: TaskSpec,
    source: Path,
    provenance: Provenance,
    mapping: ImportMapping | None,
) -> _Prepared:
    validated = validate_rows(spec, read_source(source), mapping)
    records, cutoff = _assign(project, spec, validated.records)
    n_missing = _check_usable(spec, records)
    ds_id = content_id(
        "ds",
        {
            "task": spec.name,
            "provenance": provenance,
            "rows": [*sorted(record.row_id for record in records)],
        },
    )
    return _Prepared(ds_id, provenance, records, validated, cutoff, n_missing, mapping)


def _refuse_agent(environ: Mapping[str, str], provenance: str) -> None:
    if "SUBLEDGER_AGENT" in environ and provenance == "real":
        raise SubledgerError(
            ErrorCode.E_APPROVAL_REQUIRED, "A carve of real data is a step for a person."
        )


def _quarantine_counts(prepared: _Prepared) -> dict[str, int]:
    reasons = [item.reason_code for item in prepared.validated.quarantine]
    return {reason: reasons.count(reason) for reason in sorted(set(reasons))}


def _manifest(
    spec: TaskSpec, prepared: _Prepared, source_name: str, source_sha256: str
) -> dict[str, JsonValue]:
    mapping = prepared.mapping
    return {
        "ds_id": prepared.ds_id,
        "task": spec.name,
        "task_version": spec.version,
        "task_spec_hash": spec_hash(spec),
        "provenance": prepared.provenance,
        "source_file_name": source_name,
        "source_file_sha256": source_sha256,
        "mapping": {} if mapping is None else mapping.model_dump(mode="json"),
        "split": spec.split.model_dump(mode="json", exclude={"allow_random"}),
        "counts": {
            "source_rows": prepared.validated.n_source_rows,
            "accepted": len(prepared.records),
            "train": len(prepared.of("train")),
            "dev": len(prepared.of("dev")),
            "holdout": len(prepared.of("holdout")),
            "excluded": 0,
            "quarantined": len(prepared.validated.quarantine),
        },
        "quarantine_by_reason": dict(_quarantine_counts(prepared)),
        "created_at": f"{datetime.now(UTC):%Y-%m-%dT%H:%M:%SZ}",
    }


def _frozen(project: Project, spec: TaskSpec, prepared: _Prepared, scorer: str) -> FrozenControls:
    split = spec.split
    return FrozenControls(
        gate=spec.gate.model_dump(mode="json"),
        metric=spec.metric.model_dump(mode="json"),
        split={
            "method": split.method,
            "train": split.train,
            "dev": split.dev,
            "holdout": split.holdout,
            "cutoff": prepared.cutoff,
            "group_by": list(split.group_by),
        },
        spec_hash=spec_hash(spec),
        scorer_hash=scorer,
        project_id=project.config.project_id,
        task=spec.name,
        privacy_class=spec.privacy.privacy_class.value,
        dataset_id=prepared.ds_id,
    )


def _warnings(spec: TaskSpec, prepared: _Prepared) -> list[WarningItem]:
    found: list[tuple[str, str]] = []
    if prepared.validated.unmapped:
        names = ", ".join(prepared.validated.unmapped)
        found.append(("unmapped_columns", f"Columns not used: {names}."))
    if prepared.validated.quarantine:
        count = len(prepared.validated.quarantine)
        found.append(("quarantined_rows", f"{count} rows were quarantined."))
    if spec.split.method == "random":
        found.append(("random_split", "The holdout is a random split of the rows."))
    if prepared.n_missing_labels:
        count = prepared.n_missing_labels
        found.append(("holdout_class_missing", f"{count} labels have no holdout row."))
    return [WarningItem(code=code, message=message) for code, message in found]


def _start(
    project: Project,
    spec: TaskSpec,
    request: CarveRequest,
) -> _Plan:
    """Steps 2 and 3: validate in memory, then record the pending carve."""
    source = request.file.resolve()
    if not source.is_file():
        raise _invalid("The source file does not exist.")
    digest = sha256_file(source)
    prepared = _prepare(project, spec, source, request.provenance, request.mapping)
    if sha256_file(source) != digest:
        raise _mismatch()
    project.protected().begin_carve(
        spec.name,
        source_name=source.name,
        source_sha256=digest,
        ds_id=prepared.ds_id,
        context={
            "source_path": str(source),
            "provenance": request.provenance,
            "mapping": None if request.mapping is None else request.mapping.model_dump(mode="json"),
            "split": spec.split.model_dump(mode="json"),
            "privacy_class": spec.privacy.privacy_class.value,
        },
    )
    return _Plan(prepared, source, digest)


def _resume(project: Project, spec: TaskSpec, environ: Mapping[str, str]) -> _Plan:
    """Check the recorded digest against what is left, then rebuild the prepared rows."""
    store = project.protected()
    record = store.carve_record(spec.name)
    if record is None:
        raise _invalid("There is no pending carve to resume.")
    context = store.carve_context(spec.name)
    provenance: Provenance = "real" if context["provenance"] == "real" else "synthetic"
    _refuse_agent(environ, provenance)
    if context["privacy_class"] != spec.privacy.privacy_class.value:
        raise SubledgerError(
            ErrorCode.E_PRIVACY_REFUSED, "The privacy class changed since the carve began."
        )
    if context["split"] != spec.split.model_dump(mode="json"):
        raise _invalid("The task's split changed since the carve began.")
    original = Path(str(context["source_path"]))
    sealed = store.sealed_source(spec.name)
    left = [path for path in (original, sealed) if path is not None and path.is_file()]
    if not left or any(sha256_file(path) != record.source_sha256 for path in left):
        raise _mismatch()
    mapping = context["mapping"]
    prepared = _prepare(
        project,
        spec,
        left[0],
        provenance,
        None if mapping is None else ImportMapping.model_validate(mapping),
    )
    if prepared.ds_id != record.ds_id:
        raise _invalid("The task changed since the carve began: the rows no longer match.")
    return _Plan(prepared, original, record.source_sha256)


def _finish(
    project: Project,
    spec: TaskSpec,
    plan: _Plan,
    frozen: FrozenControls,
    checkpoint: Callable[[CarveStep], None],
) -> None:
    """Steps 4 to 7. Each one is skipped or repeated safely when a carve resumes."""
    prepared, source, digest = plan.prepared, plan.source, plan.digest
    store = project.protected()
    final = project.paths().dataset_dir(spec.name, prepared.ds_id)
    partial = final.with_name(final.name + ".partial")
    if not store.has_holdout_rows(spec.name):
        store.stage_holdout(
            spec.name,
            [
                HoldoutRow(
                    row_id=r.row_id,
                    input_hash=r.input_hash,
                    group_key=r.group_key,
                    input=r.input,
                    label=r.label,
                    provenance=prepared.provenance,
                )
                for r in sorted(prepared.of("holdout"), key=lambda r: r.row_id)
            ],
        )
    if not final.exists():
        shutil.rmtree(partial, ignore_errors=True)
        write_dataset_files(
            partial,
            prepared.of("train", "dev"),
            prepared.validated.quarantine,
            _manifest(spec, prepared, source.name, digest),
        )
    checkpoint("staged")
    if store.sealed_source(spec.name) is None:
        store.seal_source(spec.name, source, digest)
    checkpoint("sealed")
    if source.is_file():
        if sha256_file(source) != digest:
            raise _mismatch()
        source.unlink()
        if source.exists():
            raise _invalid("The source file could not be deleted.")
    checkpoint("deleted")
    store.promote_holdout(spec.name)
    if not final.exists():
        partial.replace(final)
    checkpoint("moved")
    store.holdout_lock(spec.name, frozen)


def carve(
    project: Project,
    request: CarveRequest,
    *,
    scorer_hash: str,
    environ: Mapping[str, str] | None = None,
    checkpoint: Callable[[CarveStep], None] | None = None,
) -> OpResult[ImportResult]:
    """Split the first file of a task, seal the source and lock the holdout.

    `scorer_hash` is the fingerprint that the lock freezes. `environ` defaults to the process
    environment and is read for `SUBLEDGER_AGENT`.
    """
    env = os.environ if environ is None else environ
    reached: Callable[[CarveStep], None] = checkpoint or (lambda _step: None)
    spec = _load_spec(project, request.task)
    store = project.protected()
    state = store.holdout_state(spec.name)
    if state.locked:
        raise SubledgerError(ErrorCode.E_HOLDOUT_LOCKED, "The holdout of this task is locked.")
    if request.resume:
        plan = _resume(project, spec, env)
    else:
        if state.carve_state == "pending":
            raise SubledgerError(
                ErrorCode.E_HOLDOUT_NOT_LOCKED,
                "carve pending, resume with --resume",
                "Run data carve again with --resume.",
            )
        _refuse_agent(env, request.provenance)
        plan = _start(project, spec, request)
    prepared = plan.prepared
    reached("recorded")
    frozen = _frozen(project, spec, prepared, scorer_hash)
    _finish(project, spec, plan, frozen, reached)
    result = ImportResult(
        ds_id=prepared.ds_id,
        already_imported=False,
        n_source_rows=prepared.validated.n_source_rows,
        n_accepted=len(prepared.records),
        n_train=len(prepared.of("train")),
        n_dev=len(prepared.of("dev")),
        n_holdout=len(prepared.of("holdout")),
        n_quarantined=len(prepared.validated.quarantine),
        quarantine_by_reason=_quarantine_counts(prepared),
        holdout_locked=True,
        tier="T1",
        n_missing_labels=prepared.n_missing_labels,
    )
    return OpResult[ImportResult](data=result, warnings=_warnings(spec, prepared))
