"""`pipeline check` and `pipeline run` (SPEC-015 sections 1.3 to 1.5).

This module opens the file and the data, submits the jobs and measures the dev rows.
`subledger.pipelines` checks the file and runs its steps: it gets no project.
"""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Final

from pydantic import BaseModel

from subledger.api.context import bound_controls, load_task, open_project
from subledger.api.features.jobs import run_job
from subledger.api.models import (
    PipelineCheckResult,
    PipelineRequest,
    PipelineStep,
    RungDev,
    RunStartResult,
)
from subledger.api.run import (
    build_job,
    enforce_backend,
    failure_code,
    require_datasets,
    require_dev_rows,
    require_recipe,
    task_params,
)
from subledger.backends.registry import load_backend
from subledger.backends.rows import read_rows
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.fsio import atomic_write_text
from subledger.core.inputs import open_caller_file
from subledger.core.operation import OpResult
from subledger.core.privacy import PrivacyPolicy
from subledger.core.types import JsonValue
from subledger.data.materialize import materialize, select_rows
from subledger.data.models import MaterializedSets
from subledger.pipelines.builtin.rows import SelectConfig
from subledger.pipelines.checker import Pipeline, check_pipeline, read_document
from subledger.pipelines.executor import RunSetup, execute
from subledger.pipelines.registry import BUILTIN_BLOCKS
from subledger.pipelines.types import COMPARATORS, ModelValue, Record, Split
from subledger.scoring.metrics import dev_metrics
from subledger.scoring.models import DevMetrics
from subledger.storage.project import Project
from subledger.storage.runs import RunStore
from subledger.taskspec.loader import spec_hash
from subledger.taskspec.models import TaskSpec

__all__ = ["check", "run"]

_BACKEND: Final = "local-cpu"  # every built-in block of this slice runs here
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


def _records(sets: MaterializedSets, label_field: str, labels: list[str]) -> tuple[Record, ...]:
    parts: tuple[tuple[Split, Path], ...] = (("train", sets.train_path), ("dev", sets.dev_path))
    return tuple(
        Record(row.row_id, split, row.inputs, row.label)
        for split, path in parts
        for row in read_rows(path, label_field, labels)
    )


def run(request: PipelineRequest) -> OpResult[BaseModel]:
    """`pipeline.run`: check again, then run the steps as one new run, in the foreground."""
    project, pipeline, spec = _checked(request)
    _, recipe = require_recipe(spec.shape)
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
    backend = load_backend(_BACKEND, project_root=project.root)
    enforce_backend(policy, _BACKEND, backend)
    selection = select_rows(project, spec.name, dataset_ids)
    require_dev_rows(selection)
    config: dict[str, JsonValue] = {
        "task": spec.name,
        "task_version": spec.version,
        "task_spec_hash": spec_hash(spec),
        "dataset_ids": list(selection.dataset_ids),
        "dataset_hash": selection.dataset_hash,
        "backend": _BACKEND,
        "rungs": [*COMPARATORS, _CHAIN],
        "serving_rung": _CHAIN,
        "candidate": _CHAIN,
        "base_model": _CHAIN,
        "privacy_class": frozen.privacy_class,
        "params": {},
        "seed": pipeline.seed,
        "recipe_id": recipe.recipe_id,
        "pipeline_hash": pipeline.pipeline_hash,
    }
    record = RunStore(project).create(spec.name, config, None)
    artifacts = record.run_dir / "artifacts"
    jobs: dict[str, list[str]] = {}
    job_ids: list[str] = []
    try:
        sets = materialize(project, selection, record.run_dir / "inputs")
        params = task_params(spec)
        label_field = str(params["label_field"])
        labels = [str(label) for label in json.loads(str(params["labels_json"]))]

        def train(step: str, method: str, params: Mapping[str, int], *, folder: str) -> ModelValue:
            job = build_job(
                project,
                record,
                spec,
                selection,
                sets,
                backend=_BACKEND,
                method=method,
                base_model=method,
                params=dict(params),
                seed=pipeline.seed,
            )
            job_id = run_job(project, job, spec, backend)
            jobs.setdefault(step, []).append(job_id)
            job_ids.append(job_id)
            if folder != method:  # the job runner always fetches into `artifacts/<method>`
                (artifacts / method).rename(artifacts / folder)
            return ModelValue(folder, artifacts / folder)

        execute(
            pipeline,
            RunSetup(
                run_dir=record.run_dir,
                rows=_records(sets, label_field, labels),
                label_field=label_field,
                labels=tuple(labels),
                max_accepted_error=str(params["max_accepted_error"]),
                dataset_hash=selection.dataset_hash,
                train=train,
            ),
            input_hashes={"train": sets.train_sha256, "dev": sets.dev_sha256},
            jobs=jobs,
        )
        metrics: list[DevMetrics] = [
            dev_metrics(rung, artifacts / rung, sets.dev_path) for rung in (*COMPARATORS, _CHAIN)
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
            backend=_BACKEND,
            task=spec.name,
            dataset_ids=list(selection.dataset_ids),
            dataset_hash=selection.dataset_hash,
            n_train=sets.n_train,
            n_dev=sets.n_dev,
            rungs=[
                RungDev(
                    rung=m.rung, dev_correct=m.dev_correct, n_dev=m.n_dev, threshold=m.threshold
                )
                for m in metrics
            ],
        ),
        run_id=record.run_id,
        job_id=job_ids[-1] if job_ids else None,
    )
