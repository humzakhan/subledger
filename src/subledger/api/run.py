"""Operations on runs: `run start` (SPEC-013 section 1.5) and the plan it follows (SPEC-011).

`run start` asks the planner which backend trains each rung, then submits one job per rung to the
job runner and waits for it: the comparators first, the serving rung last.
"""

import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path

from pydantic import BaseModel

from subledger.api.context import bound_controls, load_task, open_project
from subledger.api.features.jobs import require_weights, run_job
from subledger.api.models import RungDev, RunStartRequest, RunStartResult, TaskPlanRequest
from subledger.backends.base import BackendProtocol, JobSpec
from subledger.backends.lookup_first import LOOKUP_FIRST, build_lookup_first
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
from subledger.planner import (
    DataProfile,
    Plan,
    PlanRung,
    RunSummary,
    backend_of,
    method_of,
    plan,
    serving_rung,
)
from subledger.registry.loader import load_registry
from subledger.scoring.metrics import dev_metrics
from subledger.scoring.models import COMPARATORS, DevMetrics
from subledger.shapes.descriptors import RecipeDescriptor, ShapeDescriptor
from subledger.shapes.enums import Shape
from subledger.shapes.registry import require_implemented
from subledger.storage.project import Project
from subledger.storage.runs import RunRecord, RunStore
from subledger.taskspec.loader import spec_hash
from subledger.taskspec.models import TaskSpec

__all__ = [
    "build_job",
    "enforce_backend",
    "failure_code",
    "require_datasets",
    "require_dev_rows",
    "require_recipe",
    "start_run",
    "task_params",
    "task_plan",
]

_DATASET_ID = re.compile(r"ds_[0-9a-f]{16}")
_INT = re.compile(r"-?[0-9]+")
# Keys that the task decides. `--param` must not override them (the gate reads two of them).
_TASK_PARAMS = frozenset(
    {"text_fields", "label_field", "labels_json", "payee_field", "max_accepted_error"}
)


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


def task_params(spec: TaskSpec) -> dict[str, bool | int | str]:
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


def require_recipe(shape: Shape) -> tuple[ShapeDescriptor, RecipeDescriptor]:
    """The descriptor and recipe of a shape, else `E_SHAPE_NOT_IMPLEMENTED`."""
    descriptor = require_implemented(shape)
    if descriptor.recipe is None:
        raise SubledgerError(ErrorCode.E_SHAPE_NOT_IMPLEMENTED, "This shape has no recipe.")
    return descriptor, descriptor.recipe


def require_datasets(project: Project, task: str, dataset_ids: Sequence[str]) -> None:
    """`E_DATASET_NOT_FOUND` unless every id names a dataset of the task."""
    for dataset_id in dataset_ids:
        if (
            _DATASET_ID.fullmatch(dataset_id) is None
            or not (project.paths().dataset_dir(task, dataset_id) / "manifest.json").is_file()
        ):
            message = "A --dataset id does not exist for this task."
            raise SubledgerError(ErrorCode.E_DATASET_NOT_FOUND, message)


def require_dev_rows(selection: Selection) -> None:
    if not selection.dev_ids:
        raise SubledgerError(
            ErrorCode.E_VALIDATION, "No dev row in the datasets, so no rung can be measured."
        )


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
    descriptor, _ = require_recipe(spec.shape)
    bound_controls(project, spec)
    folder = project.paths().dataset_dir(spec.name, "any").parent
    dataset_ids = sorted(path.parent.name for path in folder.glob("*/manifest.json"))
    data = _data_profile(project, spec.name, dataset_ids)
    methods = {method_of(descriptor, rung) for rung in descriptor.ladder}
    backends = _backends(project, methods)
    return OpResult(data=_plan(project, spec, data, backends, request.family))


def _with_backends(
    descriptor: ShapeDescriptor,
    chosen: Sequence[PlanRung],
    serving: PlanRung,
    backends: Mapping[str, BackendProtocol],
    explicit: Mapping[str, BackendProtocol],
) -> list[tuple[str, PlanRung, str]]:
    """`(method, rung, backend)`, the serving rung last. Each backend is ready with its weights."""
    known = {name: backend.capabilities() for name, backend in backends.items()}
    pinned = {name: known[name] for name in explicit} or known
    trained: list[tuple[str, PlanRung, str]] = []
    for item in [*chosen, serving]:
        method = method_of(descriptor, item.rung)
        name = backend_of(item, method, pinned if item is serving else known)
        require_weights(item.rung.model_ref, known[name])
        trained.append((method, item, name))
    return trained


def start_run(request: RunStartRequest) -> OpResult[BaseModel]:
    """`run.start`: returns `RunStartResult`. The step numbers are those of section 1.5."""
    params = _params(request.param)
    if not request.dataset:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Give at least one --dataset.")
    project = open_project(request.project)
    spec = load_task(project, request.task)  # 1
    descriptor, recipe = require_recipe(spec.shape)  # 2
    frozen = bound_controls(project, spec, request.dataset)  # 3 and 4
    require_datasets(project, spec.name, request.dataset)  # 5
    policy = PrivacyPolicy.model_validate(
        {"class": frozen.privacy_class, "allow": spec.privacy.allow}
    )
    comparators = [rung for rung in descriptor.ladder if rung.model_ref is None]
    explicit: dict[str, BackendProtocol] = {}
    if request.backend is not None:
        backend = load_backend(request.backend, project_root=project.root)  # 6
        enforce_backend(policy, request.backend, backend)  # 7: the frozen class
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
    serving = serving_rung(served, descriptor, request.rung)
    model_method = method_of(descriptor, serving.rung)
    if request.lookup_first and model_method in COMPARATORS:
        message = "--lookup-first needs a --rung that is a model, not a baseline."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    chosen = [
        item
        for item in result.rungs
        if item.rung.model_ref is None and item.rung.order != serving.rung.order
    ]
    backends = {**backends, **explicit}
    trained = _with_backends(descriptor, chosen, serving, backends, explicit)  # 6
    for _method, _item, name in trained:
        enforce_backend(policy, name, backends[name])  # 7
    selection = select_rows(project, spec.name, request.dataset)  # 8
    require_dev_rows(selection)
    backend_name = trained[-1][2]
    served_method = LOOKUP_FIRST if request.lookup_first else model_method
    built = [LOOKUP_FIRST] if request.lookup_first else []
    config: dict[str, JsonValue] = {  # 9
        "task": spec.name,
        "task_version": spec.version,
        "task_spec_hash": spec_hash(spec),
        "dataset_ids": list(selection.dataset_ids),
        "dataset_hash": selection.dataset_hash,
        "backend": backend_name,
        "rungs": [*(name for name, _, _ in trained), *built],
        "serving_rung": served_method,
        "candidate": served_method,
        "base_model": serving.rung.model_ref or model_method,
        "privacy_class": frozen.privacy_class,
        "params": dict(params),
        "seed": request.seed,
        "recipe_id": recipe.recipe_id,
    }
    record = RunStore(project).create(spec.name, config, None)  # 10: the only run id
    try:
        sets = materialize(project, selection, record.run_dir / "inputs")  # 11
        jobs = [  # 12: `--param` goes to the backend it was written for
            build_job(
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
        results, job_id = _train(
            project, record, spec, backends, jobs, sets, lookup_first=request.lookup_first
        )  # 13
    except Exception as err:
        atomic_write_text(
            record.run_dir / "failed.json", json.dumps({"code": failure_code(err)}) + "\n"
        )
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


def failure_code(err: Exception) -> str:
    if isinstance(err, OpFailure):
        return err.errors[0].code
    return err.code.value if isinstance(err, SubledgerError) else ErrorCode.E_INTERNAL.value


def enforce_backend(policy: PrivacyPolicy, name: str, backend: BackendProtocol) -> None:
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


def build_job(  # noqa: PLR0913 - the fields of one JobSpec, already validated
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
    task_keys: Mapping[str, bool | int | str] | None = None,  # default: `task_params`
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
        params={**params, **(task_params(spec) if task_keys is None else task_keys)},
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
    *,
    lookup_first: bool,
) -> tuple[list[RungDev], str | None]:
    """Run the jobs one after another. Return the dev results and the id of the last job.

    With `lookup_first` the payee lookup and the last job's model are then joined (REQ-009-40).
    """
    metrics: list[DevMetrics] = []
    job_id: str | None = None
    for job in jobs:
        job_id = run_job(project, job, spec, backends[job.backend])
        metrics.append(dev_metrics(job.method, project.root / job.output_dir, sets.dev_path))
    if lookup_first:
        joined = build_lookup_first(
            record.run_dir / "artifacts",
            jobs[-1].method,
            dev_path=sets.dev_path,
            max_accepted_error=str(spec.gate.max_accepted_error),
        )
        metrics.append(dev_metrics(LOOKUP_FIRST, joined, sets.dev_path))
    document = {"rungs": [item.model_dump(mode="json") for item in metrics]}
    atomic_write_text(record.run_dir / "dev_metrics.json", json.dumps(document) + "\n")
    results = [
        RungDev(
            rung=m.rung,
            dev_correct=m.dev_correct,
            n_dev=m.n_dev,
            threshold=m.threshold,
            n_accepted=m.automation.n_accepted,
            accepted_errors=m.automation.accepted_errors,
        )
        for m in metrics
    ]
    return results, job_id
