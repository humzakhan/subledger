"""`pipeline check`, `run`, `show` and `cancel`, and `block list` and `show` (SPEC-015 1.3 to 1.8).

This module opens the file and the data, submits the jobs and measures the dev rows.
`subledger.pipelines` checks the file, plans it and runs its steps: it gets no project.

`check` and `run` make the same plan. The plan hash covers everything a run would depend on, so
a run with `--plan-hash` refuses when any of it changed (REQ-015-14).

A background run is made here and its steps run in a second process, `drive_run`, which checks
and plans the stored text again and runs only the plan that the caller was shown.
"""

import json
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import cache, partial
from pathlib import Path
from typing import Final

from pydantic import BaseModel

from subledger.api import pipeline_upstream as upstream
from subledger.api.context import bound_controls, load_task, open_project, run_of_task
from subledger.api.features.jobs import require_weights, run_job
from subledger.api.models import (
    PipelineCheckResult,
    PipelineRequest,
    PipelineStep,
    RungDev,
    RunStartResult,
    pipeline_bytes,
)
from subledger.api.pipeline_shapes import (
    ShapeRun,
    block_backend,
    job_backend,
    job_base_model,
    job_inputs,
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
    task_params,
)
from subledger.backends.base import BackendProtocol, JobSpec
from subledger.backends.registry import load_backend
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.fsio import atomic_write_text
from subledger.core.ids import content_id, sha256_bytes
from subledger.core.inputs import open_caller_file
from subledger.core.operation import OpResult, WarningItem
from subledger.core.privacy import PrivacyClass, PrivacyPolicy
from subledger.core.types import JsonValue
from subledger.data.materialize import materialize, select_rows, selected_rows
from subledger.data.models import Selection
from subledger.hardware.detect import detect_hardware
from subledger.pipelines.builtin.rows import SelectConfig
from subledger.pipelines.builtin.train import EmbeddingHeadConfig, LoraConfig
from subledger.pipelines.checker import (
    CheckedStep,
    Pipeline,
    check_pipeline,
    read_document,
)
from subledger.pipelines.discovery import PIPELINE_FILE, block_list, block_show
from subledger.pipelines.driver import (
    RunState,
    attended,
    background_slot,
    cancel_run,
    check_cancel,
    drive,
    driver_file,
    run_state,
    start_driver,
)
from subledger.pipelines.executor import (
    PLAN_FILE,
    RunSetup,
    StepPlan,
    execute,
    plan,
    step_states,
    write_plan,
)
from subledger.pipelines.faults import Faults
from subledger.pipelines.limits import (
    check_destination,
    check_models,
    check_plugins,
    check_quotes,
    model_uses,
)
from subledger.pipelines.registry import BUILTIN_BLOCKS, load_blocks
from subledger.pipelines.reports import (
    BlockListResult,
    BlockShowResult,
    PipelineShowResult,
)
from subledger.pipelines.reuse import environment, plain
from subledger.pipelines.types import Block, ModelValue, PairRows, Record, Split
from subledger.registry.loader import load_registry
from subledger.scoring.models import DevMetrics
from subledger.shapes.enums import Shape
from subledger.storage.parquet import ColumnKind, parquet_bytes
from subledger.storage.project import Project
from subledger.storage.runs import RunRecord, RunStore
from subledger.taskspec.loader import spec_hash
from subledger.taskspec.models import TaskSpec

__all__ = [
    "BlockListRequest",
    "BlockShowRequest",
    "PipelineCancelRequest",
    "PipelineCancelResult",
    "PipelinePlanResult",
    "PipelineRunRequest",
    "PipelineShowRequest",
    "PipelineStateResult",
    "PlannedStep",
    "cancel",
    "check",
    "drive_run",
    "list_blocks",
    "run",
    "show",
    "show_block",
]

_BACKEND: Final = "local-cpu"  # every built-in block runs here, the reranker trainer aside
_CHAIN: Final = "chain"
# The driver reads these two from its run folder, and takes the project and the run as arguments.
_TEXT_FILE: Final = "pipeline.yaml"
_SHOWN_FILE: Final = "shown.json"
_DRIVER: Final = (
    "import sys; from subledger.api.pipelines import drive_run; drive_run(sys.argv[1:])"
)
_NO_RUN: Final = "run_0000000000000000"  # a job that is only quoted belongs to no run


class PipelineRunRequest(PipelineRequest):
    plan_hash: str | None = None
    background: bool = False


class PipelineShowRequest(BaseModel):
    model_config = PipelineRequest.model_config

    project: Path | None = None
    run: str


class PipelineCancelRequest(PipelineShowRequest):
    """The same two fields as `pipeline show`."""


class PipelineCancelResult(BaseModel):
    run_id: str
    state: str  # of the run, after the request


class PipelineStateResult(PipelineShowResult):
    state: str  # "queued", "running", "done", "failed", "cancelled" or "lost"
    error_code: str | None = None  # of a failed run: the code only, never a message


class _Shown(BaseModel):
    """The plan the caller saw: its hash, and the runs it copies steps from."""

    model_config = PipelineRequest.model_config

    plan_hash: str
    reused_from: list[str]


class BlockListRequest(BaseModel):
    model_config = PipelineRequest.model_config

    project: Path | None = None
    shape: str | None = None
    accepts: str | None = None
    gives: str | None = None


class BlockShowRequest(BaseModel):
    model_config = PipelineRequest.model_config

    project: Path | None = None
    name: str  # "name@version", or the name alone for its newest version


class PlannedStep(PipelineStep):
    reused: bool  # a run would copy this step from an earlier run
    reused_from: str | None  # that run


class PipelinePlanResult(PipelineCheckResult):
    """What a run of the file would do now."""

    steps: list[PlannedStep]  # pyright: ignore[reportIncompatibleVariableOverride] - a narrower row
    plan_hash: str
    privacy_class: str
    evidence: str
    quote_micro_usd: int


@dataclass(frozen=True, slots=True)
class _Ready:
    """A checked file with the data opened and the limits checked. Nothing is written yet."""

    project: Project
    pipeline: Pipeline
    spec: TaskSpec
    shape: ShapeRun
    selection: Selection
    backends: Callable[[str], BackendProtocol]
    setup: RunSetup  # with no run folder, rows or trainer yet
    quote_micro_usd: int
    data: bytes  # the pipeline, as it was read
    upstreams: tuple[upstream.Upstream, ...]  # of the `model.from_task` steps


def _backend_of(block: str, config: BaseModel | None) -> str:
    """The backend that the jobs of a step run on: a torch step names its own."""
    if isinstance(config, EmbeddingHeadConfig | LoraConfig):
        return config.backend
    return block_backend(block)


def _backends(project: Project) -> Callable[[str], BackendProtocol]:
    """Each backend the file needs, loaded once, by name."""

    @cache
    def load(name: str) -> BackendProtocol:
        return load_backend(name, project_root=project.root)

    return load


def _job_for_quote(spec: TaskSpec, method: str, backend: str, privacy_class: str) -> JobSpec:
    return JobSpec(
        schema_version=1,
        run_id=_NO_RUN,
        task=spec.name,
        task_version=spec.version,
        task_spec_hash=spec_hash(spec),
        privacy_class=PrivacyClass(privacy_class),
        backend=backend,
        base_model=method,
        method=method,
        params={},  # no estimate reads them
        dataset_hash="",  # a quote is made before any dataset is opened
        train_path="inputs/train.parquet",
        dev_path="inputs/dev.parquet",
        train_sha256="",
        dev_sha256="",
        output_dir="artifacts/quote",
        seed=0,
        budget_cap_micro_usd=0,
    )


def _privacy_class(project: Project, spec: TaskSpec) -> str:
    """The class frozen at the carve, else the class of the task file. Opens no data."""
    try:
        return bound_controls(project, spec).privacy_class
    except SubledgerError:  # no carve, or a stricter task file: `_ready` refuses both
        return spec.privacy.privacy_class.value


def _limits(  # noqa: PLR0913, PLR0917 - what the three rules read
    project: Project,
    spec: TaskSpec,
    backends: Callable[[str], BackendProtocol],
    quotes: dict[str, int],
    blocks: Mapping[str, Block],
    steps: Sequence[CheckedStep],
    faults: Faults,
) -> None:
    """Rules V9, V10 and V11. `quotes` gets the quote of each job step in micro-USD."""
    own = {"class": _privacy_class(project, spec), "allow": spec.privacy.allow}
    others = upstream.open_upstreams(project, steps)
    policy = upstream.combined(PrivacyPolicy.model_validate(own), others)
    privacy_class = policy.privacy_class.value
    configs = {step.name: step.config for step in steps}
    jobs = {
        name: _backend_of(block.descriptor.name, configs.get(name))
        for name, block in blocks.items()
        if block.descriptor.runs_as == "job"
    }
    check_plugins(blocks, policy, faults)
    runs_on: dict[str, Sequence[str]] = {}
    for name, on in jobs.items():
        capabilities = backends(on).capabilities()
        destination = (on, capabilities.data_leaves_machine, capabilities.requires_network)
        check_destination(name, policy, destination, faults)
        if on != _BACKEND:  # a backend of its own says what hardware it needs
            runs_on[name] = capabilities.hardware
    check_models(steps, load_registry(), spec.limits, detect_hardware(), faults, runs_on)
    for name, on in jobs.items():
        job = _job_for_quote(spec, blocks[name].descriptor.name, on, privacy_class)
        quotes[name] = backends(on).estimate(job).quote_micro_usd
    check_quotes(quotes, faults)


def _checked(
    request: PipelineRequest,
) -> tuple[Project, Pipeline, TaskSpec, Callable[[str], BackendProtocol], int, bytes]:
    """The project, the checked file, its task, the backends, the quote in micro-USD and the
    bytes that were checked."""
    project = open_project(request.project)
    data = pipeline_bytes(
        None if request.file is None else str(request.file),
        request.text,
        lambda name: open_caller_file(Path(name), project.root, store=project.protected().root),
    )
    document = read_document(data)
    spec = None if document.task is None else load_task(project, document.task)
    backends = _backends(project)
    quotes: dict[str, int] = {}
    limits = None if spec is None else partial(_limits, project, spec, backends, quotes)
    shape = None if spec is None else spec.shape
    pipeline = check_pipeline(document, shape, load_blocks(BUILTIN_BLOCKS).blocks, limits)
    assert spec is not None  # noqa: S101 - a file with no task is refused above
    return project, pipeline, spec, backends, sum(quotes.values()), data


def _evidence(project: Project, task: str, dataset_ids: tuple[str, ...]) -> str:
    """`smoke` when any dataset is synthetic. Read from the data now, never from an old run."""
    for dataset_id in dataset_ids:
        path = project.paths().dataset_dir(task, dataset_id) / "manifest.json"
        if json.loads(path.read_text(encoding="utf-8"))["provenance"] != "real":
            return "smoke"
    return "real"


def _ready(request: PipelineRequest, reuse_from: Sequence[str] | None = None) -> _Ready:
    """`reuse_from` limits the runs that steps are copied from. None: every run of the task."""
    project, pipeline, spec, backends, quote, data = _checked(request)
    shape = shape_run(spec)
    dataset_ids = sorted(
        {
            dataset
            for step in pipeline.steps
            if isinstance(step.config, SelectConfig)
            for dataset in step.config.datasets
        }
    )
    frozen = bound_controls(project, spec, dataset_ids)
    others = upstream.open_upstreams(project, pipeline.steps)
    own = {"class": frozen.privacy_class, "allow": spec.privacy.allow}
    policy = upstream.combined(PrivacyPolicy.model_validate(own), others)
    require_datasets(project, spec.name, dataset_ids)
    selection = select_rows(project, spec.name, dataset_ids)
    require_dev_rows(selection)
    hardware = detect_hardware()
    registry = load_registry()
    revisions: dict[str, JsonValue] = {
        step.name: model_uses(step.config, step.block.loads, registry, hardware)
        for step in pipeline.steps
    }
    step_backends = {
        step.name: (on, backends(on).capabilities().version)
        for step in pipeline.steps
        if (on := _backend_of(step.block.descriptor.name, step.config)) != _BACKEND
    }

    def no_training(
        step: str,
        method: str,
        params: Mapping[str, int | str],
        *,
        folder: str,
        data: PairRows | None = None,
    ) -> ModelValue:
        raise AssertionError  # a plan runs no step but the source of rows

    records = [
        record
        for record in RunStore(project).list(spec.name)
        if reuse_from is None or record.run_id in reuse_from
    ]
    setup = RunSetup(
        run_dir=project.root,
        rows=(),
        label_field=shape.label_field,
        labels=shape.labels,
        max_accepted_error=shape.max_accepted_error,
        dataset_hash=selection.dataset_hash,
        train=no_training,
        shape=spec.shape,
        shape_config=spec.shape_config,
        environment=environment(
            _BACKEND,
            backends(_BACKEND).capabilities().version,
            f"{hardware.os}/{hardware.arch}/{hardware.accelerator}",
        ),
        earlier=tuple(record.run_dir for record in reversed(records)),
        task_params={} if spec.shape is Shape.MATCH else task_params(spec),
        revisions=revisions,
        step_backends=step_backends,
        privacy_class=policy.privacy_class.value,
        evidence=_evidence(project, spec.name, selection.dataset_ids),
        privacy=upstream.recorded(policy, others) if others else None,
    )
    ready = _Ready(project, pipeline, spec, shape, selection, backends, setup, quote, data, others)
    return _with_upstreams(ready) if others else ready


def _with_upstreams(ready: _Ready) -> _Ready:
    """Refuse by V13, then give the plan the models of the upstream runs. Writes nothing."""
    upstream.check(ready.project, ready.spec, ready.upstreams, _records(ready)[0])
    evidence = [ready.setup.evidence] + [
        _evidence(ready.project, item.run.task, item.dataset_ids) for item in ready.upstreams
    ]
    setup = replace(
        ready.setup,
        evidence="smoke" if "smoke" in evidence else "real",
        upstream=upstream.models(ready.upstreams, None),
    )
    return replace(ready, setup=setup)


def _records(ready: _Ready) -> tuple[tuple[Record, ...], dict[str, str]]:
    """The rows of the run, and the hashes of its train and dev files. Writes nothing.

    `check` and `run` both read the rows here, so they see the same rows. The files are those
    `materialize` writes: the hash of each is in the plan hash, so a difference would make
    `--plan-hash` refuse.
    """
    selection = ready.selection
    found = selected_rows(ready.project, selection)
    columns: dict[str, ColumnKind] = dict.fromkeys(("row_id", "input_json", "label_json"), "string")
    parts: tuple[tuple[Split, tuple[str, ...]], ...] = (
        ("train", selection.train_ids),
        ("dev", selection.dev_ids),
    )
    files: dict[Split, bytes] = {
        split: parquet_bytes(columns, [dict(found[row_id]) for row_id in ids], required=True)
        for split, ids in parts
    }
    records = read_records(ready.spec, ready.shape, files)
    return records, {split: sha256_bytes(content) for split, content in files.items()}


def _plan(ready: _Ready) -> tuple[list[StepPlan], str]:
    """The steps a run would take now, and the hash of all it depends on. Writes no file."""
    rows, hashes = _records(ready)
    steps = plan(ready.pipeline, replace(ready.setup, rows=rows), input_hashes=hashes)
    assert ready.setup.environment is not None  # noqa: S101 - `_ready` sets it
    content: dict[str, JsonValue] = {
        "pipeline_hash": ready.pipeline.pipeline_hash,
        "task_spec_hash": spec_hash(ready.spec),
        "dataset_hash": ready.selection.dataset_hash,
        "inputs": dict(hashes),
        "privacy_class": ready.setup.privacy_class,
        "evidence": ready.setup.evidence,
        "environment": plain(ready.setup.environment),
        "revisions": dict(ready.setup.revisions or {}),
        "step_backends": plain(ready.setup.step_backends),
        "steps": [[s.step, s.uses, s.key, s.reused, s.reused_from] for s in steps],
        "quote_micro_usd": ready.quote_micro_usd,
    }
    # A plugin's code is no part of the package hash, and a step after a fresh one has no key.
    plugins = {s.name: s.block.code for s in ready.pipeline.steps if s.block.package is not None}
    if plugins:
        content["plugins"] = dict(plugins)
    if ready.upstreams:
        content["upstream"] = [
            [item.run.task, item.run.run_id, item.manifest_sha256] for item in ready.upstreams
        ]
        content["privacy"] = plain(ready.setup.privacy)
    return steps, content_id("plan", content)


def check(request: PipelineRequest) -> OpResult[BaseModel]:
    """`pipeline.check`: every fault of the file, or the plan of a run. Writes no run."""
    ready = _ready(request)
    steps, plan_hash = _plan(ready)
    return OpResult[BaseModel](
        data=PipelinePlanResult(
            name=ready.pipeline.name,
            task=ready.pipeline.task,
            pipeline_hash=ready.pipeline.pipeline_hash,
            n_steps=len(steps),
            steps=[
                PlannedStep(step=s.step, uses=s.uses, reused=s.reused, reused_from=s.reused_from)
                for s in steps
            ],
            plan_hash=plan_hash,
            privacy_class=ready.setup.privacy_class,
            evidence=ready.setup.evidence,
            quote_micro_usd=ready.quote_micro_usd,
        ),
        warnings=_warnings(ready),
    )


def _warnings(ready: _Ready) -> list[WarningItem]:
    """One warning for each upstream run that is not the champion of its task."""
    found: list[WarningItem] = []
    for item in ready.upstreams:
        champion = ready.project.protected().champion(item.run.task)
        if champion is None or champion.run_id != item.run.run_id:
            message = f"The upstream run of step {item.step!r} is not the champion of its task."
            found.append(WarningItem(code="upstream_not_champion", message=message))
    return found


def _allowed(ready: _Ready) -> str:
    """Refuse, before a run exists, a backend the task may not use and weights that are not
    there. Return the backend the run is recorded with."""
    allow: JsonValue = list(ready.spec.privacy.allow)
    if ready.setup.privacy is not None:  # the list that both tasks allow
        allow = ready.setup.privacy["privacy_allow"]
    policy = PrivacyPolicy.model_validate({"class": ready.setup.privacy_class, "allow": allow})
    used = _BACKEND
    enforce_backend(policy, used, ready.backends(used))
    for step in ready.pipeline.steps:
        config, block = step.config, step.block.descriptor
        on = _backend_of(block.name, config)
        if block.runs_as != "job" or on == _BACKEND:
            continue
        enforce_backend(policy, on, ready.backends(on))
        base_model = (
            config.base_model
            if isinstance(config, EmbeddingHeadConfig | LoraConfig)
            else job_base_model("pair_reranker")
        )
        require_weights(base_model, ready.backends(on).capabilities())  # with `model fetch` hint
        used = on
    return used


def _create(ready: _Ready, backend: str) -> RunRecord:
    spec, selection, pipeline = ready.spec, ready.selection, ready.pipeline
    config: dict[str, JsonValue] = {
        "task": spec.name,
        "task_version": spec.version,
        "task_spec_hash": spec_hash(spec),
        "dataset_ids": list(selection.dataset_ids),
        "dataset_hash": selection.dataset_hash,
        "backend": backend,
        "rungs": [*ready.shape.comparators, _CHAIN],
        "serving_rung": _CHAIN,
        "candidate": _CHAIN,
        "base_model": _CHAIN,
        "privacy_class": ready.setup.privacy_class,
        "params": {},
        "seed": pipeline.seed,
        "recipe_id": ready.shape.recipe_id,
        "pipeline_hash": pipeline.pipeline_hash,
        **(ready.setup.privacy or {}),
    }
    return RunStore(ready.project).create(spec.name, config, None)


@dataclass(frozen=True, slots=True)
class _Done:
    n_train: int
    n_dev: int
    metrics: list[DevMetrics]
    job_ids: list[str]

    def document(self) -> str:
        """`dev_metrics.json`."""
        return json.dumps({"rungs": [item.model_dump(mode="json") for item in self.metrics]}) + "\n"


def _execute(ready: _Ready, record: RunRecord, check: Callable[[], None]) -> _Done:
    """Run the steps of a new run and measure its dev rows. `check` raises to stop the run."""
    project, pipeline, spec, selection = (
        ready.project,
        ready.pipeline,
        ready.spec,
        ready.selection,
    )
    shape = ready.shape
    artifacts = record.run_dir / "artifacts"
    configs = {step.name: step.config for step in pipeline.steps}
    jobs: dict[str, list[str]] = {}
    job_ids: list[str] = []
    sets = materialize(project, selection, record.run_dir / "inputs")

    def train(
        step: str,
        method: str,
        params: Mapping[str, int | str],
        *,
        folder: str,
        data: PairRows | None = None,
    ) -> ModelValue:
        check()
        keys, job_sets = job_inputs(
            spec, shape, method, sets, data, record.run_dir / "steps" / step
        )
        config = configs[step]
        torch = isinstance(config, EmbeddingHeadConfig | LoraConfig)
        name = config.backend if torch else job_backend(method)
        job = build_job(
            project,
            record,
            spec,
            job_sets,
            backend=name,
            method=method,
            base_model=config.base_model if torch else job_base_model(method),
            params=dict(params),
            seed=pipeline.seed,
            output_dir=artifacts / folder,
            task_keys=keys,
        )
        job_id = run_job(project, job, spec, ready.backends(name))
        jobs.setdefault(step, []).append(job_id)
        job_ids.append(job_id)
        return ModelValue(folder, artifacts / folder)

    rows, _ = _records(ready)
    execute(
        pipeline,
        replace(
            ready.setup,
            run_dir=record.run_dir,
            rows=rows,
            train=train,
            check=check,
            upstream=upstream.models(ready.upstreams, artifacts),
        ),
        input_hashes={"train": sets.train_sha256, "dev": sets.dev_sha256},
        jobs=jobs,
    )
    metrics = [
        rung_metrics(spec, rung, artifacts / rung, sets.dev_path)
        for rung in (*shape.comparators, _CHAIN)
    ]
    return _Done(sets.n_train, sets.n_dev, metrics, job_ids)


def _record_failure(record: RunRecord, err: Exception) -> None:
    atomic_write_text(
        record.run_dir / "failed.json", json.dumps({"code": failure_code(err)}) + "\n"
    )


class _Failure(BaseModel):
    code: str


def _error_code(record: RunRecord) -> str | None:
    path = record.run_dir / "failed.json"
    return _Failure.model_validate_json(path.read_bytes()).code if path.is_file() else None


def _started(ready: _Ready, record: RunRecord, done: _Done | None) -> OpResult[BaseModel]:
    """The result of `pipeline.run`. With `done` None the run goes on in the background."""
    selection = ready.selection
    metrics = [] if done is None else done.metrics
    job_id = done.job_ids[-1] if done is not None and done.job_ids else None
    return OpResult[BaseModel](
        data=RunStartResult(
            run_id=record.run_id,
            backend=str(record.config["backend"]),
            task=ready.spec.name,
            dataset_ids=list(selection.dataset_ids),
            dataset_hash=selection.dataset_hash,
            n_train=len(selection.train_ids) if done is None else done.n_train,
            n_dev=len(selection.dev_ids) if done is None else done.n_dev,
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
        job_id=job_id,
        warnings=_plugin_warnings(ready.pipeline),
    )


def _in_background(ready: _Ready, record: RunRecord, steps: list[StepPlan], plan_hash: str) -> None:
    write_plan(ready.pipeline, record.run_dir)  # `pipeline show` answers before the first step
    shown = _Shown(
        plan_hash=plan_hash,
        reused_from=sorted({step.reused_from for step in steps if step.reused_from is not None}),
    )
    start_driver(
        record.run_dir,
        # `-P`: the working directory, which may be the project, never supplies modules.
        [sys.executable, "-P", "-c", _DRIVER, str(ready.project.root), record.run_id],
        {_TEXT_FILE: ready.data, _SHOWN_FILE: shown.model_dump_json().encode("utf-8")},
    )


def drive_run(arguments: Sequence[str]) -> None:
    """The driver process of one background run: `PROJECT RUN_ID`."""
    root, run_id = arguments
    project = open_project(Path(root))
    record = RunStore(project).get(run_id)
    check = partial(check_cancel, record.run_dir)
    finished: list[_Done] = []

    def work() -> None:
        try:
            shown = _Shown.model_validate_json(
                driver_file(record.run_dir, _SHOWN_FILE).read_bytes()
            )
            text = driver_file(record.run_dir, _TEXT_FILE).read_bytes().decode("utf-8")
            ready = _ready(PipelineRequest(project=project.root, text=text), shown.reused_from)
            _allowed(ready)
            if _plan(ready)[1] != shown.plan_hash:
                raise _stale()
            finished.append(_execute(ready, record, check))
        except Exception as err:
            _record_failure(record, err)
            raise

    def measure() -> str:
        return finished[0].document()  # `work` fills `finished`, so look it up only now

    drive(project, run_id, work, measure)


def _stale() -> SubledgerError:
    return SubledgerError(
        ErrorCode.E_PLAN_STALE,
        "The plan changed since this plan hash was made.",
        next_tool="pipeline_check",
    )


def run(request: PipelineRunRequest) -> OpResult[BaseModel]:
    """`pipeline.run`: check again, then run the steps as one new run, here or in a driver."""
    ready = _ready(request)
    backend = _allowed(ready)
    steps, plan_hash = _plan(ready) if request.background or request.plan_hash else ([], "")
    if request.plan_hash is not None and plan_hash != request.plan_hash:
        raise _stale()
    if request.background:
        with background_slot(ready.project):
            record = _create(ready, backend)
            _in_background(ready, record, steps, plan_hash)
        return _started(ready, record, None)
    record = _create(ready, backend)
    with attended(record.run_dir):
        try:
            done = _execute(ready, record, lambda: None)
            atomic_write_text(record.run_dir / "dev_metrics.json", done.document())
        except Exception as err:
            _record_failure(record, err)
            raise
    return _started(ready, record, done)


def _named_run(request: PipelineShowRequest) -> tuple[Project, RunRecord]:
    project = open_project(request.project)
    found = RunStore(project).get(request.run)
    return project, run_of_task(project, found.task, request.run)


def cancel(request: PipelineCancelRequest) -> OpResult[BaseModel]:
    """`pipeline.cancel`: stop the current job of a background run and start no later step."""
    project, record = _named_run(request)
    state, ended = cancel_run(project, record.run_id)
    warnings = (
        [WarningItem(code="already_terminal", message="The run has ended already.")]
        if ended
        else []
    )
    return OpResult[BaseModel](
        data=PipelineCancelResult(run_id=record.run_id, state=state.value),
        warnings=warnings,
        run_id=record.run_id,
    )


def _plugin_warnings(pipeline: Pipeline) -> list[WarningItem]:
    if all(step.block.package is None for step in pipeline.steps):
        return []
    text = "This run uses plugin blocks. A chain that serves one is scored on synthetic data only."
    return [WarningItem(code="plugin_blocks", message=text)]


def show(request: PipelineShowRequest) -> OpResult[BaseModel]:
    """`pipeline.show`: the state of a run, and the state, reuse and output hashes of each step."""
    project, record = _named_run(request)
    planned = record.run_dir / "steps" / PLAN_FILE
    if not planned.is_file():
        raise SubledgerError(ErrorCode.E_VALIDATION, "This run was not made from a pipeline.")
    # A run that was never announced and has not ended is one that nothing reports on.
    state = run_state(project, record.run_id) or RunState.LOST
    steps = step_states(record.run_dir, run=state.value)
    return OpResult[BaseModel](
        data=PipelineStateResult(
            run_id=record.run_id,
            state=state.value,
            task=record.task,
            pipeline_hash=str(record.config["pipeline_hash"]),
            steps=steps,
            error_code=_error_code(record) if state is RunState.FAILED else None,
        ),
        run_id=record.run_id,
    )


def list_blocks(request: BlockListRequest) -> OpResult[BaseModel]:
    """`block.list`: one line for each block, and how to write the file."""
    if request.shape is not None and request.shape not in {shape.value for shape in Shape}:
        raise SubledgerError(
            ErrorCode.E_VALIDATION,
            "No shape has that name.",
            path="/shape",
            expected="shape",
            actual="unknown shape",
            choices=[shape.value for shape in Shape],
        )
    registry = load_blocks(BUILTIN_BLOCKS)
    lines = block_list(
        registry.blocks,
        shape=None if request.shape is None else Shape(request.shape),
        accepts=request.accepts,
        gives=request.gives,
    )
    warnings = [
        WarningItem(
            code="plugin_skipped",
            message=f"The plugin {found.entry} is not registered: {found.reason}.",
        )
        for found in registry.skipped
    ]
    return OpResult[BaseModel](
        data=BlockListResult(blocks=lines, file=PIPELINE_FILE), warnings=warnings
    )


def show_block(request: BlockShowRequest) -> OpResult[BaseModel]:
    """`block.show`: the descriptor, the config schema and one valid example step."""
    registry = load_blocks(BUILTIN_BLOCKS)
    blocks = registry.blocks
    versions = [block for block in blocks.values() if block.descriptor.name == request.name]
    newest = max(versions, key=lambda block: block.descriptor.version, default=None)
    block = blocks.get(request.name, newest)
    if block is None:
        reasons = {found.entry: found.reason for found in registry.skipped}
        reason = reasons.get(request.name)
        raise SubledgerError(
            ErrorCode.E_BLOCK_UNKNOWN,
            "No block has this name and version."
            if reason is None
            else f"This plugin block is not registered: {reason}.",
            path="/name",
            expected="name@version of a block",
            actual="unknown block",
            choices=list(blocks),
            next_tool="block_list",
        )
    shown: BlockShowResult = block_show(block)
    return OpResult[BaseModel](data=shown)
