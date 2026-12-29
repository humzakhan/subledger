"""`pipeline check` and `pipeline run` (SPEC-015 sections 1.3 to 1.5).

This module opens the file and the data, submits the jobs and measures the dev rows.
`subledger.pipelines` checks the file and runs its steps: it gets no project.
"""

import json
from collections.abc import Mapping
from typing import Final

from pydantic import BaseModel

from subledger.api.context import bound_controls, load_task, open_project
from subledger.api.features.jobs import require_weights, run_job
from subledger.api.models import (
    PipelineCheckResult,
    PipelineRequest,
    PipelineStep,
    RungDev,
    RunStartResult,
)
from subledger.api.pipeline_shapes import (
    job_backend,
    job_base_model,
    job_inputs,
    needs_reranker,
    read_records,
    rung_metrics,
    shape_run,
)
from subledger.api.run import (
    build_job,
    enforce_backend,
    failure_code,
    require_datasets,
    require_dev_rows,
)
from subledger.backends.registry import load_backend
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.fsio import atomic_write_text
from subledger.core.inputs import open_caller_file
from subledger.core.operation import OpResult
from subledger.core.privacy import PrivacyPolicy
from subledger.core.types import JsonValue
from subledger.data.materialize import materialize, select_rows
from subledger.pipelines.builtin.rows import SelectConfig
from subledger.pipelines.checker import Pipeline, check_pipeline, read_document
from subledger.pipelines.executor import RunSetup, execute
from subledger.pipelines.registry import BUILTIN_BLOCKS
from subledger.pipelines.types import ModelValue, PairRows
from subledger.scoring.models import DevMetrics
from subledger.storage.project import Project
from subledger.storage.runs import RunStore
from subledger.taskspec.loader import spec_hash
from subledger.taskspec.models import TaskSpec

__all__ = ["check", "run"]

_BACKEND: Final = "local-cpu"  # every built-in block runs here, the reranker trainer aside
_CHAIN: Final = "chain"
_MAX_FILE_BYTES: Final = 1_048_576


def _checked(request: PipelineRequest) -> tuple[Project, Pipeline, TaskSpec]:
    project = open_project(request.project)
    try:
        with open_caller_file(request.file, project.root, store=project.protected().root) as handle:
            data = handle.read(_MAX_FILE_BYTES + 1)
    except OSError as err:
        raise SubledgerError(ErrorCode.E_VALIDATION, "The pipeline file cannot be read.") from err
    if len(data) > _MAX_FILE_BYTES:
        raise SubledgerError(ErrorCode.E_VALIDATION, "The pipeline file is larger than 1 MiB.")
    document = read_document(data)
    spec = None if document.task is None else load_task(project, document.task)
    pipeline = check_pipeline(document, None if spec is None else spec.shape, BUILTIN_BLOCKS)
    assert spec is not None  # noqa: S101 - a file with no task is refused above
    return project, pipeline, spec


def check(request: PipelineRequest) -> OpResult[BaseModel]:
    """`pipeline.check`: every fault of the file, or its steps in run order. Writes nothing."""
    _, pipeline, _ = _checked(request)
    steps = [
        PipelineStep(
            step=step.name,
            uses=f"{step.block.descriptor.name}@{step.block.descriptor.version}",
        )
        for step in pipeline.steps
    ]
    return OpResult[BaseModel](
        data=PipelineCheckResult(
            name=pipeline.name,
            task=pipeline.task,
            pipeline_hash=pipeline.pipeline_hash,
            n_steps=len(steps),
            steps=steps,
        )
    )


def run(request: PipelineRequest) -> OpResult[BaseModel]:
    """`pipeline.run`: check again, then run the steps as one new run, in the foreground."""
    project, pipeline, spec = _checked(request)
    plan = shape_run(spec)
    dataset_ids = sorted(
        {
            dataset
            for step in pipeline.steps
            if isinstance(step.config, SelectConfig)
            for dataset in step.config.datasets
        }
    )
    frozen = bound_controls(project, spec, dataset_ids)
    require_datasets(project, spec.name, dataset_ids)
    policy = PrivacyPolicy.model_validate(
        {"class": frozen.privacy_class, "allow": spec.privacy.allow}
    )
    names = [_BACKEND]
    if needs_reranker(pipeline):
        names.append(job_backend("pair_reranker"))
    backends = {name: load_backend(name, project_root=project.root) for name in names}
    for name, backend in backends.items():
        enforce_backend(policy, name, backend)
    if needs_reranker(pipeline):  # refused before a run exists, with the `model fetch` hint
        require_weights(job_base_model("pair_reranker"), backends[names[-1]].capabilities())
    selection = select_rows(project, spec.name, dataset_ids)
    require_dev_rows(selection)
    config: dict[str, JsonValue] = {
        "task": spec.name,
        "task_version": spec.version,
        "task_spec_hash": spec_hash(spec),
        "dataset_ids": list(selection.dataset_ids),
        "dataset_hash": selection.dataset_hash,
        "backend": names[-1],
        "rungs": [*plan.comparators, _CHAIN],
        "serving_rung": _CHAIN,
        "candidate": _CHAIN,
        "base_model": _CHAIN,
        "privacy_class": frozen.privacy_class,
        "params": {},
        "seed": pipeline.seed,
        "recipe_id": plan.recipe_id,
        "pipeline_hash": pipeline.pipeline_hash,
    }
    record = RunStore(project).create(spec.name, config, None)
    artifacts = record.run_dir / "artifacts"
    jobs: dict[str, list[str]] = {}
    job_ids: list[str] = []
    try:
        sets = materialize(project, selection, record.run_dir / "inputs")

        def train(
            step: str,
            method: str,
            params: Mapping[str, int | str],
            *,
            folder: str,
            data: PairRows | None = None,
        ) -> ModelValue:
            keys, job_sets = job_inputs(
                spec, plan, method, sets, data, record.run_dir / "steps" / step
            )
            name = job_backend(method)
            job = build_job(
                project,
                record,
                spec,
                selection,
                job_sets,
                backend=name,
                method=method,
                base_model=job_base_model(method),
                params=dict(params),
                seed=pipeline.seed,
                task_keys=keys,
            )
            job_id = run_job(project, job, spec, backends[name])
            jobs.setdefault(step, []).append(job_id)
            job_ids.append(job_id)
            if folder != method:  # the job runner always fetches into `artifacts/<method>`
                (artifacts / method).rename(artifacts / folder)
            return ModelValue(folder, artifacts / folder)

        execute(
            pipeline,
            RunSetup(
                run_dir=record.run_dir,
                rows=read_records(spec, plan, sets),
                label_field=plan.label_field,
                labels=plan.labels,
                max_accepted_error=plan.max_accepted_error,
                dataset_hash=selection.dataset_hash,
                train=train,
                shape=spec.shape,
                shape_config=spec.shape_config,
            ),
            input_hashes={"train": sets.train_sha256, "dev": sets.dev_sha256},
            jobs=jobs,
        )
        metrics: list[DevMetrics] = [
            rung_metrics(spec, rung, artifacts / rung, sets.dev_path)
            for rung in (*plan.comparators, _CHAIN)
        ]
        document = {"rungs": [item.model_dump(mode="json") for item in metrics]}
        atomic_write_text(record.run_dir / "dev_metrics.json", json.dumps(document) + "\n")
    except Exception as err:
        atomic_write_text(
            record.run_dir / "failed.json", json.dumps({"code": failure_code(err)}) + "\n"
        )
        raise
    return OpResult[BaseModel](
        data=RunStartResult(
            run_id=record.run_id,
            backend=names[-1],
            task=spec.name,
            dataset_ids=list(selection.dataset_ids),
            dataset_hash=selection.dataset_hash,
            n_train=sets.n_train,
            n_dev=sets.n_dev,
            rungs=[
                RungDev(
                    rung=m.rung,
                    dev_correct=m.dev_correct,
                    n_dev=m.n_dev,
                    threshold=m.threshold,
                    n_accepted=m.automation.n_accepted,
                    accepted_errors=m.automation.accepted_errors,
                )
                for m in metrics
            ],
        ),
        run_id=record.run_id,
        job_id=job_ids[-1] if job_ids else None,
    )
