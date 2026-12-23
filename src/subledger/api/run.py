"""Operations on runs: `run start` (SPEC-013 section 1.5) and the plan it follows (SPEC-011).

`run start` asks the planner which backend trains each rung, then submits one job per rung to the
job runner and waits for it: the comparators first, the serving rung last.
"""

import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Final

from pydantic import BaseModel

from subledger.api.context import bound_controls, load_task, open_project
from subledger.api.models import RungDev, RunStartRequest, RunStartResult, TaskPlanRequest
from subledger.backends.base import BackendProtocol, JobSpec
from subledger.backends.registry import list_backends, load_backend
from subledger.core.errors import ErrorCode, OpFailure, SubledgerError
from subledger.core.fsio import atomic_write_text
from subledger.core.ids import canonical_json
from subledger.core.operation import OpResult
from subledger.core.privacy import (
    Destination,
    DestinationKind,
    PrivacyClass,
    PrivacyPolicy,
    enforce_privacy,
)
from subledger.core.types import JsonValue
from subledger.data.materialize import materialize, select_rows
from subledger.data.models import MaterializedSets, Selection
from subledger.data.profile import profile_dataset
from subledger.hardware.detect import detect_hardware
from subledger.jobs.models import SubmitRequest
from subledger.jobs.runner import SubprocessRunner
from subledger.jobs.service import cancel_job, submit_job, wait_job
from subledger.planner import DataProfile, Plan, PlanRung, RunSummary, method_of, plan
from subledger.registry.loader import load_registry
from subledger.scoring.metrics import dev_metrics
from subledger.scoring.models import DevMetrics
from subledger.shapes.descriptors import ShapeDescriptor
from subledger.shapes.registry import require_implemented
from subledger.storage.project import Project
from subledger.storage.runs import RunRecord, RunStore
from subledger.taskspec.loader import spec_hash
from subledger.taskspec.models import TaskSpec

__all__ = ["start_run", "task_plan"]

_DATASET_ID = re.compile(r"ds_[0-9a-f]{16}")
_INT = re.compile(r"-?[0-9]+")
_JOB_TIMEOUT_S: Final = 6 * 3600  # per rung: a local fine-tune trains for hours
_POLL_MS: Final = 50
# Keys that the task decides. `--param` must not override them (the gate reads two of them).
_TASK_PARAMS = frozenset(
    {"text_fields", "label_field", "labels_json", "payee_field", "max_accepted_error"}
)
_REFUSALS: Final = {
    "privacy": ErrorCode.E_PRIVACY_REFUSED,
    "unverified_model": ErrorCode.E_MODEL_UNVERIFIED,
}


class _DevDocument(BaseModel):
    """`dev_metrics.json` of a run."""

    rungs: list[DevMetrics]


def _params(pairs: list[str]) -> dict[str, bool | int | str]:
    params: dict[str, bool | int | str] = {}
    for pair in pairs:
        key, separator, text = pair.partition("=")
        if not separator or not key or key in _TASK_PARAMS:
            message = "Each --param is KEY=VALUE with a key that the task file does not set."
            raise SubledgerError(ErrorCode.E_VALIDATION, message)
        if text in ("true", "false"):
            params[key] = text == "true"
        else:
            params[key] = int(text) if _INT.fullmatch(text) else text
    return params


def _task_params(spec: TaskSpec) -> dict[str, bool | int | str]:
    config = spec.shape_config
    text_fields = config["text_fields"]
    fields = text_fields if isinstance(text_fields, list) else [text_fields]
    return {
        "text_fields": ",".join(str(field) for field in fields),
        "label_field": str(config["label_field"]),
        "labels_json": canonical_json(config["labels"]).decode("utf-8"),
        "payee_field": str(config["payee_field"]),
        "max_accepted_error": str(spec.gate.max_accepted_error),  # a metric, not money
    }


def _backends(project: Project, methods: set[str]) -> dict[str, BackendProtocol]:
    """Load installed backends by name until the ready local ones offer every method.

    Stopping there keeps the slow capability probe of an accelerator backend out of a run that
    does not need it.
    """
    loaded: dict[str, BackendProtocol] = {}
    missing = set(methods)
    for name in list_backends():
        if not missing:
            break
        try:
            backend = load_backend(name, project_root=project.root)
        except SubledgerError as err:
            if err.code is not ErrorCode.E_BACKEND_UNAVAILABLE:
                raise
            continue
        capabilities = backend.capabilities()
        loaded[name] = backend
        if capabilities.ready and not capabilities.data_leaves_machine:
            missing -= set(capabilities.methods)
    return loaded


def _data_profile(project: Project, task: str, dataset_ids: Sequence[str]) -> DataProfile:
    """The visible rows of the datasets, as the planner reads them. No holdout row."""
    profiles = [profile_dataset(project, task, dataset_id) for dataset_id in dataset_ids]
    labels: dict[str, int] = {}
    for profile in profiles:
        for label, count in profile.label_counts.items():
            labels[label] = labels.get(label, 0) + count
    provenance = {profile.provenance for profile in profiles}
    return DataProfile(
        n_train=sum(profile.n_train for profile in profiles),
        n_val=sum(profile.n_dev for profile in profiles),
        label_counts=dict(sorted(labels.items())),
        provenance="real"
        if provenance == {"real"}
        else "synthetic"
        if provenance == {"synthetic"}
        else "mixed",
    )


def _history(project: Project, spec: TaskSpec, descriptor: ShapeDescriptor) -> list[RunSummary]:
    """The DEV results of the earlier runs of this task version, oldest first.

    Reads `dev_metrics.json` only, never a holdout report.
    """
    spec_id = spec_hash(spec)
    primary = spec.metric.primary
    summaries: list[RunSummary] = []
    for record in RunStore(project).list(spec.name):
        path = record.run_dir / "dev_metrics.json"
        if record.config.get("task_spec_hash") != spec_id or not path.is_file():
            continue
        for item in _DevDocument.model_validate_json(path.read_bytes()).rungs:
            trained = [r for r in descriptor.ladder if method_of(descriptor, r) == item.rung]
            if len(trained) > 1:  # several sizes share a method: the config names the model
                trained = [r for r in trained if r.model_ref == record.config.get("base_model")]
            if not trained or primary not in item.metrics:
                continue
            summaries.append(
                RunSummary(
                    run_id=record.run_id,
                    rung_order=trained[0].order,
                    primary_metric=primary,
                    dev_primary=item.metrics[primary].value,
                    cost_micro_usd=0,
                    dev_metrics={name: metric.value for name, metric in item.metrics.items()},
                )
            )
    return summaries


def _plan(
    project: Project,
    spec: TaskSpec,
    data: DataProfile,
    backends: Mapping[str, BackendProtocol],
    family: str = "auto",
) -> Plan:
    descriptor = require_implemented(spec.shape)
    return plan(
        spec,
        data,
        detect_hardware(),
        load_registry(),
        _history(project, spec, descriptor),
        {name: backend.capabilities() for name, backend in backends.items()},
        family=family,
    )


def task_plan(request: TaskPlanRequest) -> OpResult[BaseModel]:
    """`task.plan`: the ladder of a carved task and the rung to train next. Trains nothing."""
    project = open_project(request.project)
    spec = load_task(project, request.task)
    descriptor = require_implemented(spec.shape)
    bound_controls(project, spec)
    folder = project.paths().dataset_dir(spec.name, "any").parent
    dataset_ids = sorted(path.parent.name for path in folder.glob("*/manifest.json"))
    data = _data_profile(project, spec.name, dataset_ids)
    methods = {method_of(descriptor, rung) for rung in descriptor.ladder}
    backends = _backends(project, methods)
    return OpResult(data=_plan(project, spec, data, backends, request.family))


def _serving(result: Plan, descriptor: ShapeDescriptor, wanted: str) -> PlanRung:
    """The rung `--rung` names: a method, a model id of the ladder, or `auto`."""
    if wanted == "auto":
        if result.next_order is None:
            message = "The plan has no rung left to try: see `task plan`."
            raise SubledgerError(ErrorCode.E_VALIDATION, message)
        return result.rungs[result.next_order]
    named = [
        item
        for item in result.rungs
        if wanted in (method_of(descriptor, item.rung), item.rung.model_ref)
    ]
    if not named:
        message = "--rung is `auto`, a training method or a model id of the ladder."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    return next((item for item in named if item.status != "blocked"), named[0])


def _usable(item: PlanRung) -> str:
    """The backend of a rung. A blocked rung is refused with its reason."""
    if item.backend is None:
        code = _REFUSALS.get(item.reason, ErrorCode.E_BACKEND_UNAVAILABLE)
        name = item.rung.model_ref or item.rung.kind.value
        raise SubledgerError(code, f"The rung {name} cannot run here: {item.reason}.")
    return item.backend


def start_run(request: RunStartRequest) -> OpResult[BaseModel]:
    """`run.start`: returns `RunStartResult`. The step numbers are those of section 1.5."""
    params = _params(request.param)
    if not request.dataset:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Give at least one --dataset.")
    project = open_project(request.project)
    spec = load_task(project, request.task)  # 1
    descriptor = require_implemented(spec.shape)  # 2
    if descriptor.recipe is None:
        raise SubledgerError(ErrorCode.E_SHAPE_NOT_IMPLEMENTED, "This shape has no recipe.")
    frozen = bound_controls(project, spec, request.dataset)  # 3 and 4
    for dataset_id in request.dataset:  # 5
        if (
            _DATASET_ID.fullmatch(dataset_id) is None
            or not (project.paths().dataset_dir(spec.name, dataset_id) / "manifest.json").is_file()
        ):
            message = "A --dataset id does not exist for this task."
            raise SubledgerError(ErrorCode.E_DATASET_NOT_FOUND, message)
    policy = PrivacyPolicy.model_validate(
        {"class": frozen.privacy_class, "allow": spec.privacy.allow}
    )
    comparators = [rung for rung in descriptor.ladder if rung.model_ref is None]
    explicit: dict[str, BackendProtocol] = {}
    if request.backend is not None:
        backend = load_backend(request.backend, project_root=project.root)  # 6
        _enforce(policy, request.backend, backend)  # 7: the frozen class
        explicit = {request.backend: backend}
    asked = [
        rung
        for rung in descriptor.ladder
        if request.rung in ("auto", method_of(descriptor, rung), rung.model_ref)
    ]
    methods = {method_of(descriptor, rung) for rung in [*comparators, *asked]}
    backends = _backends(project, methods)  # 6
    data = _data_profile(project, spec.name, request.dataset)
    result = _plan(project, spec, data, backends)
    served = _plan(project, spec, data, explicit) if explicit else result
    serving = _serving(served, descriptor, request.rung)
    chosen = [result.rungs[r.order] for r in comparators if r.order != serving.rung.order]
    trained = [
        (method_of(descriptor, item.rung), item, _usable(item)) for item in [*chosen, serving]
    ]
    backends = {**backends, **explicit}
    for _method, _item, name in trained:
        _enforce(policy, name, backends[name])  # 7
    selection = select_rows(project, spec.name, request.dataset)  # 8
    method, _, backend_name = trained[-1]
    config: dict[str, JsonValue] = {  # 9
        "task": spec.name,
        "task_version": spec.version,
        "task_spec_hash": spec_hash(spec),
        "dataset_ids": list(selection.dataset_ids),
        "dataset_hash": selection.dataset_hash,
        "backend": backend_name,
        "rungs": [name for name, _, _ in trained],
        "serving_rung": method,
        "candidate": method,
        "base_model": serving.rung.model_ref or method,
        "privacy_class": frozen.privacy_class,
        "params": dict(params),
        "seed": request.seed,
        "recipe_id": descriptor.recipe.recipe_id,
    }
    record = RunStore(project).create(spec.name, config, None)  # 10: the only run id
    try:
        sets = materialize(project, selection, record.run_dir / "inputs")  # 11
        if sets.n_dev == 0:  # nothing to predict, so no metric could mean anything
            message = "The datasets hold no dev row, so no rung can be measured."
            raise SubledgerError(ErrorCode.E_JOB_FAILED, message)
        jobs = [  # 12: `--param` goes to the backend it was written for
            _job(
                project,
                record,
                spec,
                selection,
                sets,
                backend=name,
                method=trained_method,
                base_model=item.rung.model_ref or trained_method,
                params=params if name == backend_name else {},
                seed=request.seed,
            )
            for trained_method, item, name in trained
        ]
        results, job_id = _train(project, record, spec, backends, jobs, sets)  # 13
    except Exception as err:
        atomic_write_text(record.run_dir / "failed.json", json.dumps({"code": _code(err)}) + "\n")
        raise
    return OpResult[BaseModel](
        data=RunStartResult(
            run_id=record.run_id,
            backend=backend_name,
            task=spec.name,
            dataset_ids=list(selection.dataset_ids),
            dataset_hash=selection.dataset_hash,
            n_train=sets.n_train,
            n_dev=sets.n_dev,
            rungs=results,
        ),
        run_id=record.run_id,
        job_id=job_id,
    )


def _code(err: Exception) -> str:
    if isinstance(err, OpFailure):
        return err.errors[0].code
    return err.code.value if isinstance(err, SubledgerError) else ErrorCode.E_INTERNAL.value


def _enforce(policy: PrivacyPolicy, name: str, backend: BackendProtocol) -> None:
    capabilities = backend.capabilities()
    enforce_privacy(
        policy,
        Destination(
            kind=DestinationKind.BACKEND,
            name=name,
            data_leaves_machine=capabilities.data_leaves_machine,
            requires_network=capabilities.requires_network,
        ),
    )


def _job(  # noqa: PLR0913 - the fields of one JobSpec, already validated
    project: Project,
    record: RunRecord,
    spec: TaskSpec,
    selection: Selection,
    sets: MaterializedSets,
    *,
    backend: str,
    method: str,
    base_model: str,
    params: dict[str, bool | int | str],
    seed: int,
) -> JobSpec:
    def relative(path: Path) -> str:
        return path.resolve().relative_to(project.root.resolve()).as_posix()

    return JobSpec(
        schema_version=1,
        run_id=record.run_id,
        task=spec.name,
        task_version=spec.version,
        task_spec_hash=spec_hash(spec),
        privacy_class=PrivacyClass(str(record.config["privacy_class"])),
        backend=backend,
        base_model=base_model,
        method=method,
        params={**params, **_task_params(spec)},
        dataset_hash=selection.dataset_hash,
        train_path=relative(sets.train_path),
        dev_path=relative(sets.dev_path),
        train_sha256=sets.train_sha256,
        dev_sha256=sets.dev_sha256,
        output_dir=relative(record.run_dir / "artifacts" / method),
        seed=seed,
        budget_cap_micro_usd=0,
    )


def _train(  # noqa: PLR0913, PLR0917 - the run, its jobs and what measures them
    project: Project,
    record: RunRecord,
    spec: TaskSpec,
    backends: Mapping[str, BackendProtocol],
    jobs: list[JobSpec],
    sets: MaterializedSets,
) -> tuple[list[RungDev], str | None]:
    """Run the jobs one after another. Return the dev results and the id of the last job."""
    metrics: list[DevMetrics] = []
    job_id: str | None = None
    for job in jobs:
        submitted = submit_job(
            project,
            SubmitRequest(run_id=record.run_id, job_spec=job),
            spec,
            backends[job.backend],
            SubprocessRunner(),
        )
        job_id = submitted.job_id
        if job_id is None:  # only a dry run has none
            raise SubledgerError(ErrorCode.E_INTERNAL, "The job was not submitted.")
        try:
            wait_job(project, job_id, timeout_s=_JOB_TIMEOUT_S, poll_interval_ms=_POLL_MS)
        except OpFailure as failure:
            if failure.errors[0].code == ErrorCode.E_JOB_TIMEOUT:
                cancel_job(project, job_id)
            raise
        metrics.append(dev_metrics(job.method, project.root / job.output_dir, sets.dev_path))
    document = {"rungs": [item.model_dump(mode="json") for item in metrics]}
    atomic_write_text(record.run_dir / "dev_metrics.json", json.dumps(document) + "\n")
    results = [
        RungDev(rung=m.rung, dev_correct=m.dev_correct, n_dev=m.n_dev, threshold=m.threshold)
        for m in metrics
    ]
    return results, job_id
