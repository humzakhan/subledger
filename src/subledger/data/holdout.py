"""The staged, resumable `data carve` (SPEC-006 section 1.6)."""

import os
import shutil
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict

from subledger.core.errors import ErrorCode, SubledgerError, WarningItem
from subledger.core.ids import content_id, sha256_bytes, sha256_file
from subledger.core.operation import OpResult
from subledger.core.types import JsonValue
from subledger.data.cases import case_counts, row_date, validate_source
from subledger.data.dataset import (
    DatasetRecord,
    build_manifest,
    quarantine_counts,
    write_dataset_files,
)
from subledger.data.importer import SourceTable, Validated, read_source, read_source_bytes
from subledger.data.lock import project_lock
from subledger.data.models import CarveRequest, ImportMapping, ImportResult
from subledger.data.split import EVALUATION_KIND, partition, time_cutoffs
from subledger.shapes.classify import payee_key
from subledger.shapes.enums import Shape
from subledger.storage.project import Project
from subledger.storage.records import FrozenControls, HoldoutRow, Provenance
from subledger.taskspec.loader import load_task_file, spec_hash
from subledger.taskspec.models import TaskSpec

__all__ = ["CarveStep", "carve"]

_MIN_LABELS: Final = 2
# Reported to `checkpoint` after each step, so a test can stop a carve there.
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


class _Summary(BaseModel):
    """What the lock and the result need. Kept in the carve context, so a resume can finish
    when the original is gone without reading the sealed copy."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    spec_hash: str
    cutoff: dict[str, JsonValue] | None
    holdout_hash: str
    n_source_rows: int
    n_accepted: int
    n_train: int
    n_dev: int
    n_holdout: int
    n_duplicates_dropped: int = 0  # absent in a carve recorded before M1
    quarantine_by_reason: dict[str, int]
    n_missing_labels: int
    unmapped: list[str]
    first_record: str | None = None  # a Match time split only (SPEC-006 section 1.4)


@dataclass(frozen=True, slots=True)
class _Plan:
    """What the steps after the pending record work from."""

    ds_id: str
    summary: _Summary
    source: Path
    digest: str
    prepared: _Prepared | None  # None when the original is gone: everything is staged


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
    holdout_cut, dev_cut = time_cutoffs(
        sorted(str(row_date(spec, r.input)) for r in records), split
    )

    def name(value: str) -> str:
        if value >= holdout_cut:
            return "holdout"
        return "dev" if value >= dev_cut else "train"

    assigned = [replace(r, split=name(str(row_date(spec, r.input)))) for r in records]
    return assigned, {"dev_cut": dev_cut, "holdout_cut": holdout_cut}


def _too_small(code: str, detail: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_HOLDOUT_TOO_SMALL, f"{code}: {detail}")


def _check_usable_cases(spec: TaskSpec, holdout: list[DatasetRecord]) -> None:
    """The rules of a Match task on its holdout cases (SPEC-006 section 1.3a)."""
    counts = case_counts(spec, holdout)
    if counts.n_records < spec.gate.min_holdout_rows:
        raise _too_small("holdout_too_small", "the holdout is below gate.min_holdout_rows.")
    if counts.n_linked_units < spec.gate.min_units:
        detail = "the holdout holds fewer units with a true link than gate.min_units."
        raise _too_small("units_too_few", detail)


def _check_usable(spec: TaskSpec, records: list[DatasetRecord]) -> int:
    """Apply the usable-partition rules (F-03-13). Return `n_missing_labels`."""
    parts = {name: [r for r in records if r.split == name] for name in ("train", "dev", "holdout")}
    if not all(parts.values()):
        raise _too_small("partition_empty", "train, dev and holdout must each hold rows.")
    if spec.shape is Shape.MATCH:  # no class rules, and no label list
        _check_usable_cases(spec, parts["holdout"])
        return 0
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
    table: SourceTable,
    provenance: Provenance,
    mapping: ImportMapping | None,
) -> _Prepared:
    validated = validate_source(spec, table, mapping)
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


def _first_record(spec: TaskSpec, holdout: list[DatasetRecord]) -> str | None:
    """The date of the earliest record in any holdout case of a Match task with a time split.

    The scorer compares upstream rows with it and reads no row for that. No result returns it.
    """
    field = spec.split.time_field
    if spec.shape is not Shape.MATCH or spec.split.method != "time" or field is None:
        return None
    cases = [case.input["records"] for case in holdout]
    return min(
        str(record[field])
        for records in cases
        if isinstance(records, list)
        for record in records
        if isinstance(record, dict)
    )


def _refuse_agent(environ: Mapping[str, str], provenance: str) -> None:
    if "SUBLEDGER_AGENT" in environ and provenance == "real":
        raise SubledgerError(
            ErrorCode.E_APPROVAL_REQUIRED, "A carve of real data is a step for a person."
        )


def _summary(spec: TaskSpec, prepared: _Prepared) -> _Summary:
    return _Summary(
        spec_hash=spec_hash(spec),
        cutoff=prepared.cutoff,
        holdout_hash=content_id("hh", [*sorted(r.row_id for r in prepared.of("holdout"))]),
        n_source_rows=prepared.validated.n_source_rows,
        n_accepted=len(prepared.records),
        n_train=len(prepared.of("train")),
        n_dev=len(prepared.of("dev")),
        n_holdout=len(prepared.of("holdout")),
        n_duplicates_dropped=prepared.validated.n_duplicates_dropped,
        quarantine_by_reason=quarantine_counts(prepared.validated.quarantine),
        n_missing_labels=prepared.n_missing_labels,
        unmapped=prepared.validated.unmapped,
        first_record=_first_record(spec, prepared.of("holdout")),
    )


def _frozen(project: Project, spec: TaskSpec, plan: _Plan, scorer: str) -> FrozenControls:
    split = spec.split
    frozen_split: dict[str, JsonValue] = {
        "method": split.method,
        "train": split.train,
        "dev": split.dev,
        "holdout": split.holdout,
        "cutoff": plan.summary.cutoff,
        "group_by": list(split.group_by),
        "evaluation_kind": EVALUATION_KIND[split.method],
    }
    if plan.summary.first_record is not None:  # a Classify split keeps the keys it had
        frozen_split["first_record"] = plan.summary.first_record
    return FrozenControls(
        gate=spec.gate.model_dump(mode="json"),
        metric=spec.metric.model_dump(mode="json"),
        split=frozen_split,
        spec_hash=spec_hash(spec),
        scorer_hash=scorer,
        project_id=project.config.project_id,
        task=spec.name,
        privacy_class=spec.privacy.privacy_class.value,
        dataset_id=plan.ds_id,
    )


def _warnings(spec: TaskSpec, summary: _Summary) -> list[WarningItem]:
    found: list[tuple[str, str]] = []
    if summary.unmapped:
        names = ", ".join(summary.unmapped)
        found.append(("unmapped_columns", f"Columns not used: {names}."))
    if summary.quarantine_by_reason:
        count = sum(summary.quarantine_by_reason.values())
        found.append(("quarantined_rows", f"{count} rows were quarantined."))
    if spec.split.method == "random":
        found.append(("random_split", "The holdout is a random split of the rows."))
    if summary.n_missing_labels:
        count = summary.n_missing_labels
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
    content = source.read_bytes() if request.content is None else request.content
    digest = sha256_bytes(content)
    table = read_source_bytes(content, source.suffix.lower())
    prepared = _prepare(project, spec, table, request.provenance, request.mapping)
    if sha256_file(source) != digest:
        raise _mismatch()
    if project.protected().has_holdout_rows(spec.name):
        raise _invalid("The protected store already holds holdout rows for this task.")
    summary = _summary(spec, prepared)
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
            "summary": summary.model_dump(mode="json"),
        },
    )
    return _Plan(prepared.ds_id, summary, source, digest, prepared)


def _resume(project: Project, spec: TaskSpec, environ: Mapping[str, str]) -> _Plan:
    """Check the recorded digest against what is left, then rebuild what is still needed."""
    store = project.protected()
    record = store.carve_record(spec.name)
    if record is None:
        raise _invalid("There is no pending carve to resume.")
    context = store.carve_context(spec.name)
    stored = context["provenance"]
    if stored not in ("real", "synthetic"):
        raise _invalid("The pending carve has an unknown provenance.")
    provenance: Provenance = "real" if stored == "real" else "synthetic"
    _refuse_agent(environ, provenance)
    if context["privacy_class"] != spec.privacy.privacy_class.value:
        raise SubledgerError(
            ErrorCode.E_PRIVACY_REFUSED, "The privacy class changed since the carve began."
        )
    if context["split"] != spec.split.model_dump(mode="json"):
        raise _invalid("The task's split changed since the carve began.")
    original = Path(str(context["source_path"]))
    sealed = store.sealed_matches(spec.name)
    present = original.is_file()
    if (
        sealed is False
        or (present and sha256_file(original) != record.source_sha256)
        or (not present and sealed is None)
    ):
        raise _mismatch()
    if not present:
        summary = _Summary.model_validate(context["summary"])
        if summary.spec_hash != spec_hash(spec):
            raise _invalid("The task changed since the carve began: restore task.yaml.")
        return _Plan(record.ds_id, summary, original, record.source_sha256, None)
    mapping = context["mapping"]
    prepared = _prepare(
        project,
        spec,
        read_source(original),
        provenance,
        None if mapping is None else ImportMapping.model_validate(mapping),
    )
    if prepared.ds_id != record.ds_id:
        raise _invalid("The task changed since the carve began: the rows no longer match.")
    return _Plan(record.ds_id, _summary(spec, prepared), original, record.source_sha256, prepared)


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
    final = project.paths().dataset_dir(spec.name, plan.ds_id)
    partial = final.with_name(final.name + ".partial")
    if prepared is not None:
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
                build_manifest(
                    spec,
                    ds_id=prepared.ds_id,
                    provenance=prepared.provenance,
                    source_name=source.name,
                    source_sha256=digest,
                    mapping=prepared.mapping,
                    n_source_rows=prepared.validated.n_source_rows,
                    records=prepared.records,
                    quarantine=prepared.validated.quarantine,
                    n_excluded=0,
                ),
            )
    elif not (final.exists() or (partial / "manifest.json").is_file()):
        raise _invalid("The staged dataset is missing.")
    # Before the original is deleted: the rows to be locked are the rows of this file.
    store.verify_holdout_rows(spec.name, plan.summary.holdout_hash)
    checkpoint("staged")
    if store.sealed_matches(spec.name) is None:
        store.seal_source(spec.name, source, digest)
    checkpoint("sealed")
    if source.is_file():
        if sha256_file(source) != digest:
            raise _mismatch()
        source.unlink()
        if source.exists():
            raise _invalid("The source file could not be deleted.")
    checkpoint("deleted")
    store.promote_holdout(spec.name, plan.summary.holdout_hash)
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
    with project_lock(project):
        return _carve(project, spec, request, scorer=scorer_hash, env=env, reached=reached)


def _carve(  # noqa: PLR0913 - the arguments of `carve`, with the spec it loaded
    project: Project,
    spec: TaskSpec,
    request: CarveRequest,
    *,
    scorer: str,
    env: Mapping[str, str],
    reached: Callable[[CarveStep], None],
) -> OpResult[ImportResult]:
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
    reached("recorded")
    _finish(project, spec, plan, _frozen(project, spec, plan, scorer), reached)
    summary = plan.summary
    result = ImportResult(
        ds_id=plan.ds_id,
        already_imported=False,
        n_source_rows=summary.n_source_rows,
        n_accepted=summary.n_accepted,
        n_train=summary.n_train,
        n_dev=summary.n_dev,
        n_holdout=summary.n_holdout,
        n_quarantined=sum(summary.quarantine_by_reason.values()),
        n_duplicates_dropped=summary.n_duplicates_dropped,
        quarantine_by_reason=summary.quarantine_by_reason,
        holdout_locked=True,
        tier="T1",
        n_missing_labels=summary.n_missing_labels,
    )
    return OpResult[ImportResult](data=result, warnings=_warnings(spec, summary))
