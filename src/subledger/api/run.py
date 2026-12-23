"""Operations on runs (SPEC-013 section 1.5)."""

import json
import re
from pathlib import Path
from typing import Final

from pydantic import BaseModel

from subledger.api.context import bound_controls, load_task, open_project
from subledger.api.models import RungDev, RunStartRequest, RunStartResult
from subledger.backends.base import BackendProtocol, JobSpec, wait_for_job
from subledger.backends.registry import load_backend
from subledger.core.errors import ErrorCode, SubledgerError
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
from subledger.scoring.metrics import dev_metrics
from subledger.scoring.models import DevMetrics
from subledger.shapes.descriptors import ShapeDescriptor
from subledger.shapes.registry import require_implemented
from subledger.storage.project import Project
from subledger.storage.runs import RunRecord, RunStore
from subledger.taskspec.loader import spec_hash
from subledger.taskspec.models import TaskSpec

__all__ = ["start_run"]

_DATASET_ID = re.compile(r"ds_[0-9a-f]{16}")
_INT = re.compile(r"-?[0-9]+")
_JOB_TIMEOUT_S: Final = 3600.0  # per rung: the local CPU rungs train for minutes, not hours
# Keys that the task decides. `--param` must not override them (the gate reads two of them).
_TASK_PARAMS = frozenset(
    {"text_fields", "label_field", "labels_json", "payee_field", "max_accepted_error"}
)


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
    backend = load_backend(request.backend, project_root=project.root)  # 6
    capabilities = backend.capabilities()
    enforce_privacy(  # 7: the frozen class
        PrivacyPolicy.model_validate({"class": frozen.privacy_class, "allow": spec.privacy.allow}),
        Destination(
            kind=DestinationKind.BACKEND,
            name=request.backend,
            data_leaves_machine=capabilities.data_leaves_machine,
            requires_network=capabilities.requires_network,
        ),
    )
    selection = select_rows(project, spec.name, request.dataset)  # 8
    rungs = list(descriptor.recipe.training_methods)
    candidate = rungs[-1]
    spec_id = spec_hash(spec)
    config: dict[str, JsonValue] = {  # 9
        "task": spec.name,
        "task_version": spec.version,
        "task_spec_hash": spec_id,
        "dataset_ids": list(selection.dataset_ids),
        "dataset_hash": selection.dataset_hash,
        "backend": request.backend,
        "rungs": list(rungs),
        "serving_rung": candidate,
        "candidate": candidate,
        "privacy_class": frozen.privacy_class,
        "params": dict(params),
        "seed": request.seed,
        "recipe_id": descriptor.recipe.recipe_id,
    }
    record = RunStore(project).create(spec.name, config, None)  # 10: the only run id
    try:
        sets = materialize(project, selection, record.run_dir / "inputs")  # 11
        jobs = _jobs(project, record, spec, descriptor, selection, sets, request, params)  # 12
        results = _train(project, record, backend, jobs, sets)  # 13
    except Exception as err:
        code = err.code if isinstance(err, SubledgerError) else ErrorCode.E_INTERNAL
        atomic_write_text(record.run_dir / "failed.json", json.dumps({"code": code.value}) + "\n")
        raise
    return OpResult[BaseModel](
        data=RunStartResult(
            run_id=record.run_id,
            backend=request.backend,
            task=spec.name,
            dataset_ids=list(selection.dataset_ids),
            dataset_hash=selection.dataset_hash,
            n_train=sets.n_train,
            n_dev=sets.n_dev,
            rungs=results,
        ),
        run_id=record.run_id,
    )


def _jobs(  # noqa: PLR0913, PLR0917 - the inputs of one JobSpec, already validated
    project: Project,
    record: RunRecord,
    spec: TaskSpec,
    descriptor: ShapeDescriptor,
    selection: Selection,
    sets: MaterializedSets,
    request: RunStartRequest,
    params: dict[str, bool | int | str],
) -> list[JobSpec]:
    def relative(path: Path) -> str:
        return path.resolve().relative_to(project.root.resolve()).as_posix()

    methods = [] if descriptor.recipe is None else descriptor.recipe.training_methods
    return [
        JobSpec(
            schema_version=1,
            run_id=record.run_id,
            task=spec.name,
            task_version=spec.version,
            task_spec_hash=spec_hash(spec),
            privacy_class=PrivacyClass(str(record.config["privacy_class"])),
            backend=request.backend,
            base_model=rung.model_ref or method,  # M0 has no registry; a rule has no model
            method=method,
            params={**params, **_task_params(spec)},
            dataset_hash=selection.dataset_hash,
            train_path=relative(sets.train_path),
            dev_path=relative(sets.dev_path),
            train_sha256=sets.train_sha256,
            dev_sha256=sets.dev_sha256,
            output_dir=relative(record.run_dir / "artifacts" / method),
            seed=request.seed,
            budget_cap_micro_usd=0,
        )
        for method, rung in zip(
            methods, [r for r in descriptor.ladder if r.min_milestone == "M0"], strict=True
        )
    ]


def _train(
    project: Project,
    record: RunRecord,
    backend: BackendProtocol,
    jobs: list[JobSpec],
    sets: MaterializedSets,
) -> list[RungDev]:
    metrics: list[DevMetrics] = []
    for job in jobs:
        handle = backend.submit(job)
        if wait_for_job(backend, handle, timeout_s=_JOB_TIMEOUT_S).state != "succeeded":
            raise SubledgerError(ErrorCode.E_JOB_FAILED, f"The {job.method} job did not succeed.")
        artifact_dir = project.root / job.output_dir
        backend.fetch_artifacts(handle, artifact_dir)
        metrics.append(dev_metrics(job.method, artifact_dir, sets.dev_path))
    document = {"rungs": [item.model_dump(mode="json") for item in metrics]}
    atomic_write_text(record.run_dir / "dev_metrics.json", json.dumps(document) + "\n")
    return [
        RungDev(rung=m.rung, dev_correct=m.dev_correct, n_dev=m.n_dev, threshold=m.threshold)
        for m in metrics
    ]
