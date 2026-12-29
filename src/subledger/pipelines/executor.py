"""Run the steps of a checked pipeline one after another, and write its lock file.

The executor cuts every table to the role of the port that reads it: train rows for `fit`, dev
rows for `tune`, and both without labels for `apply` (REQ-015-04).

A step that an earlier run finished with the same step key is copied instead of run. The same
walk, without running anything, gives the plan.

`started.json` says that a step began, for `pipeline show` only. A step is finished when it has
its record, `step.json`: reuse and the lock file read nothing else.
"""

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, fields, replace
from pathlib import Path
from typing import Final

from pydantic import BaseModel

from subledger.backends.registry import load_predictor
from subledger.core.fsio import atomic_write_bytes
from subledger.core.ids import canonical_json
from subledger.core.types import JsonValue
from subledger.pipelines.checker import CheckedStep, Pipeline
from subledger.pipelines.reports import StepState
from subledger.pipelines.reuse import (
    Environment,
    KeyParts,
    StepRecord,
    digest,
    find_records,
    plain,
    read_record,
    restore,
    step_key,
    store,
    unchanged,
    write_record,
)
from subledger.pipelines.tables import flagged
from subledger.pipelines.types import (
    PAIRS,
    BlockContext,
    ChainStep,
    ModelValue,
    Record,
    Table,
    TrainJob,
    Use,
)
from subledger.shapes.enums import Shape

__all__ = [
    "PLAN_FILE",
    "RunSetup",
    "StepPlan",
    "execute",
    "key_parts",
    "plan",
    "step_states",
    "write_plan",
]

PLAN_FILE: Final = "plan.json"
_STARTED_FILE: Final = "started.json"
# Of a run: the states in which a step that began and has no record can be found.
_ACTIVE: Final = frozenset({"queued", "running"})
# The fields of `BlockContext` that hold rows, a place or a function. Rows count as inputs.
# `plugin_inputs` follows from the keys of the inputs.
_NOT_IN_KEY: Final = frozenset({"rows", "out_dir", "train", "plugin_inputs", "upstream"})


def _go() -> None:
    """A run that nothing can cancel."""


@dataclass(frozen=True, slots=True)
class RunSetup:
    """What `api` opens and passes in. `train` submits a job and waits for it."""

    run_dir: Path
    rows: tuple[Record, ...]  # the visible train and dev rows, with labels
    label_field: str
    labels: tuple[str, ...]
    max_accepted_error: str
    dataset_hash: str
    train: TrainJob
    shape: Shape = Shape.CLASSIFY
    # Of a Match task: what `bind` and the units read. A row's label is then the JSON of its links.
    shape_config: Mapping[str, JsonValue] = field(default_factory=dict[str, JsonValue])
    # For reuse. With no environment, nothing is reused.
    environment: Environment | None = None
    earlier: tuple[Path, ...] = ()  # run folders of the same task, newest first
    task_params: Mapping[str, bool | int | str] | None = None
    revisions: Mapping[str, JsonValue] | None = None  # step to the models it loads
    # Step to (backend, version), for a step whose job does not run on `environment.backend`.
    step_backends: Mapping[str, tuple[str, str]] = field(default_factory=dict[str, tuple[str, str]])
    privacy_class: str = ""  # of the task now
    evidence: str = ""  # of the data now
    # Asked before each step is run or copied. It raises when the run must stop.
    check: Callable[[], None] = _go
    # Of a run that uses another task: the model of each `model.from_task` step, and what the
    # chain records about where it came from.
    upstream: Mapping[str, ModelValue] = field(default_factory=dict[str, ModelValue])
    privacy: Mapping[str, JsonValue] | None = None


@dataclass(frozen=True, slots=True)
class StepPlan:
    step: str
    uses: str
    key: str | None
    reused: bool
    reused_from: str | None = None  # the run id


def _view(table: Table, use: Use) -> Table:
    if use == "apply":
        return replace(table, records=tuple(replace(r, label=None) for r in table.records))
    split = "train" if use == "fit" else "dev"
    return replace(table, records=tuple(r for r in table.records if r.split == split))


def _inputs(
    step: CheckedStep,
    values: Mapping[tuple[str, str], object],
    truth: Mapping[str, str | None],
) -> dict[str, object]:
    found: dict[str, object] = {}
    for port, ref in step.inputs.items():
        value = values[ref]
        spec = step.block.descriptor.inputs[port]
        if isinstance(value, Table):
            value = _view(value, spec.use)
            if PAIRS in spec.accepts and spec.use != "apply":
                value = flagged(value, truth)
        found[port] = value
    return found


def _uses(step: CheckedStep) -> str:
    return f"{step.block.descriptor.name}@{step.block.descriptor.version}"


def _judged_by_plugin(pipeline: Pipeline, freeze: CheckedStep) -> bool:
    """True when a plugin block is anywhere upstream of the threshold or the comparators.

    The walk does not go into the chain's own `output`: a plugin that only the candidate model
    needs does not change what the gate judges the candidate by.
    """
    steps = {step.name: step for step in pipeline.steps}
    candidate = freeze.inputs.get("output")
    todo = [ref for port, ref in freeze.inputs.items() if port != "output"]
    seen: set[str] = set()
    while todo:
        name, _port = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        if steps[name].block.package is not None:
            return True
        todo += [ref for ref in steps[name].inputs.values() if ref != candidate]
    return False


def _context(pipeline: Pipeline, setup: RunSetup, step: CheckedStep) -> BlockContext:
    source = step.block.descriptor.phase == "source"
    unit_fields = setup.shape_config.get("unit_fields")
    return BlockContext(
        step=step.name,
        seed=pipeline.seed,
        label_field=setup.label_field,
        labels=setup.labels,
        max_accepted_error=setup.max_accepted_error,
        dataset_hash=setup.dataset_hash,
        rows=Table(setup.rows if source else ()),
        out_dir=setup.run_dir / "artifacts" / "chain",
        train=setup.train,
        shape=setup.shape,
        unit_fields=tuple(map(str, unit_fields)) if isinstance(unit_fields, list) else (),
        plugin_inputs=step.block.descriptor.phase == "freeze" and _judged_by_plugin(pipeline, step),
        upstream=setup.upstream.get(step.name),
        privacy=setup.privacy,
    )


def key_parts(  # noqa: PLR0913, PLR0917 - what the key is made of
    pipeline: Pipeline,
    setup: RunSetup,
    step: CheckedStep,
    inputs: Mapping[str, object],
    upstream: Mapping[str, str | None],
    input_hashes: Mapping[str, str],
) -> KeyParts:
    assert setup.environment is not None  # noqa: S101 - the caller has one
    environment = setup.environment
    context = _context(pipeline, setup, step)
    descriptor = step.block.descriptor
    values = {
        item.name: plain(getattr(context, item.name))
        for item in fields(context)
        if item.name not in _NOT_IN_KEY
    }
    backend, version = setup.step_backends.get(
        step.name, (environment.backend, environment.backend_version)
    )
    return KeyParts(
        block=descriptor.name,
        version=descriptor.version,
        block_code=step.block.code,
        backend=backend,
        backend_version=version,
        backend_code=environment.code.package,
        config=step.config.model_dump(mode="json"),
        inputs={
            port: {"key": upstream[ref[0]], "port": ref[1], "value": digest(inputs[port])}
            for port, ref in sorted(step.inputs.items())
        },
        context=values,
        files=dict(input_hashes),
        task_params=dict(setup.task_params or {}),
        shape_config=dict(setup.shape_config),
        base_model_revision=(setup.revisions or {}).get(step.name),
        libraries=dict(environment.code.libraries),
        python=environment.code.python,
        accelerator=environment.accelerator,
    )


def _config(step: CheckedStep, shape_config: Mapping[str, JsonValue]) -> BaseModel:
    """The config an apply step runs with and the chain stores: bound to the task when needed."""
    bind = step.block.bind
    return step.config if bind is None else bind(step.config, shape_config)


def _link(
    step: CheckedStep,
    inputs: Mapping[str, object],
    rows: Sequence[Record],
    shape_config: Mapping[str, JsonValue],
) -> Table:
    """The table an apply step gives: its rows, and how to build them again."""
    [(table_port, table)] = [(p, v) for p, v in inputs.items() if isinstance(v, Table)]
    models = {p: v for p, v in inputs.items() if isinstance(v, ModelValue)}
    link = ChainStep(
        step.name,
        step.block,
        _config(step, shape_config),
        table_port,
        {p: m.name for p, m in models.items()},
    )
    recipe = None if table.recipe is None else (*table.recipe, link)
    members = {**table.members, **{model.name: model for model in models.values()}}
    return Table(tuple(rows), recipe, members)


def _apply(
    step: CheckedStep, inputs: Mapping[str, object], shape_config: Mapping[str, JsonValue]
) -> dict[str, object]:
    """Call the apply function of the block, and remember it for the chain."""
    block = step.block
    assert block.apply is not None  # noqa: S101 - an apply block has `apply`
    [table] = [v for v in inputs.values() if isinstance(v, Table)]
    outputs = block.apply(
        _config(step, shape_config),
        {p: load_predictor(v.directory) for p, v in inputs.items() if isinstance(v, ModelValue)},
        [record.values for record in table.records],
    )
    records = [
        Record(record.row_id, record.split, output, None)
        for record, output in zip(table.records, outputs, strict=True)
    ]
    [port] = block.descriptor.outputs
    return {port: _link(step, inputs, records, shape_config)}


def _run(
    pipeline: Pipeline, setup: RunSetup, step: CheckedStep, inputs: Mapping[str, object]
) -> dict[str, object]:
    if step.block.descriptor.phase == "apply":
        return _apply(step, inputs, setup.shape_config)
    assert step.block.run is not None  # noqa: S101 - every other block has `run`
    return step.block.run(_context(pipeline, setup, step), step.config, inputs)


def _copied(
    setup: RunSetup,
    step: CheckedStep,
    key: str,
    inputs: Mapping[str, object],
    run_dir: Path | None,
) -> tuple[dict[str, object], str] | None:
    """The checked outputs of an earlier run with this key, and that run's id, else None."""
    for old_dir, record in find_records(setup.earlier, step.name, key):
        restored = restore(old_dir, record, step.block, run_dir)
        if restored is None:
            continue
        outputs = {
            port: _link(step, inputs, value.records, setup.shape_config)
            if isinstance(value, Table)
            else value
            for port, value in restored.outputs.items()
        }
        if all(digest(value) == record.outputs[port].digest for port, value in outputs.items()):
            return outputs, old_dir.name
        restored.discard()
    return None


def _walk(
    pipeline: Pipeline,
    setup: RunSetup,
    input_hashes: Mapping[str, str],
    jobs: Mapping[str, list[str]] | None,
) -> tuple[list[StepPlan], dict[str, JsonValue]]:
    """Take each step in order. With `jobs` None nothing is written, and only the source runs."""
    blocks = [step.block for step in pipeline.steps]
    current = setup.environment is not None and unchanged(blocks)
    truth = {row.row_id: row.label for row in setup.rows}
    values: dict[tuple[str, str], object] = {}
    keys: dict[str, str | None] = {}
    fresh: set[str] = set()  # steps that run, so every step after them runs too
    taken: list[StepPlan] = []
    record: dict[str, JsonValue] = {}
    for step in pipeline.steps:
        if jobs is not None:
            setup.check()
            _write_started(setup.run_dir, step)
        source = step.block.descriptor.phase == "source"
        ready = all(ref in values for ref in step.inputs.values())
        inputs = _inputs(step, values, truth) if ready else {}
        deps = {name for name, _ in step.inputs.values()}
        key, outputs, reused_from = None, None, None
        keyed = bool(step.block.code)  # False: a plugin whose files cannot be listed
        if current and keyed and ready and not source and not deps & fresh:
            key = step_key(key_parts(pipeline, setup, step, inputs, keys, input_hashes))
            found = _copied(setup, step, key, inputs, None if jobs is None else setup.run_dir)
            if found is not None:
                outputs, reused_from = found
        if outputs is None:
            if not source:
                fresh.add(step.name)
            run = source or jobs is not None
            outputs = _run(pipeline, setup, step, inputs) if run else {}
            if run and not source:
                # A training job loads code from disk, so the disk is read again after the step.
                current = current and unchanged(blocks)
                # The key is made again here, because an input may be new in this run.
                key = (
                    step_key(key_parts(pipeline, setup, step, inputs, keys, input_hashes))
                    if current and keyed and ready
                    else None
                )
        keys[step.name] = key
        values.update({(step.name, port): value for port, value in outputs.items()})
        reused = reused_from is not None
        taken.append(StepPlan(step.name, _uses(step), key, reused, reused_from))
        if jobs is None:
            continue
        kinds = step.block.descriptor.outputs
        stored = {
            port: store(setup.run_dir, step.name, port, kinds[port], value)
            for port, value in outputs.items()
        }
        write_record(
            setup.run_dir,
            StepRecord(
                step=step.name,
                uses=_uses(step),
                key=key,
                reused=reused,
                reused_from=reused_from,
                privacy_class=setup.privacy_class,
                evidence=setup.evidence,
                outputs=stored,
            ),
        )
        record[step.name] = {
            "uses": _uses(step),
            "inputs": {port: _hash_of(record, ref) for port, ref in sorted(step.inputs.items())},
            "outputs": {port: output.hash for port, output in stored.items()},
            "job_ids": list(jobs.get(step.name, [])),
            "reused": reused,
            "reused_from": reused_from,
            **_plugin(step),
        }
    return taken, record


def write_plan(pipeline: Pipeline, run_dir: Path) -> None:
    """The steps of a run in run order, so that they can be shown before the first one runs."""
    steps: list[JsonValue] = [{"step": s.name, "uses": _uses(s)} for s in pipeline.steps]
    (run_dir / "steps").mkdir(parents=True, exist_ok=True)
    atomic_write_bytes(run_dir / "steps" / PLAN_FILE, canonical_json(steps))


def _plugin(step: CheckedStep) -> dict[str, JsonValue]:
    """What the lock file says of a plugin step. Nothing for a built-in step."""
    package = step.block.package
    if package is None:
        return {}
    found: dict[str, JsonValue] = {
        "package": package.name,
        "version": package.version,
        "code_hash": step.block.code or None,
    }
    return {"plugin": found}


def plan(pipeline: Pipeline, setup: RunSetup, *, input_hashes: Mapping[str, str]) -> list[StepPlan]:
    """What a run would do now. Earlier files are checked where they are: nothing is written."""
    return _walk(pipeline, setup, input_hashes, None)[0]


def _write_started(run_dir: Path, step: CheckedStep) -> None:
    folder = run_dir / "steps" / step.name
    folder.mkdir(parents=True, exist_ok=True)
    content: JsonValue = {"step": step.name, "uses": _uses(step)}
    atomic_write_bytes(folder / _STARTED_FILE, canonical_json(content))


def step_states(run_dir: Path, *, run: str) -> list[StepState]:
    """Each step of the run in run order, from its files. `run` is the state of the run.

    A step that began and has no record is in the state of the run. One that never began is
    `queued` while the run goes on, else `not_run`. A run can fail with no step begun and
    unfinished, as when its data cannot be written: its first step with no record then failed.
    """
    items = json.loads((run_dir / "steps" / PLAN_FILE).read_text(encoding="utf-8"))
    records = {item["step"]: read_record(run_dir, item["step"]) for item in items}
    begun = {
        name
        for name, done in records.items()
        if done is None and (run_dir / "steps" / name / _STARTED_FILE).is_file()
    }
    unplaced = run == "failed" and not begun
    states: list[StepState] = []
    for item in items:
        done = records[item["step"]]
        state = "done"
        if done is None:
            if item["step"] in begun:
                state = run
            elif unplaced:
                state, unplaced = "failed", False
            else:
                state = "queued" if run in _ACTIVE else "not_run"
        outputs = {} if done is None else {p: o.hash for p, o in done.outputs.items()}
        states.append(
            StepState(
                step=item["step"],
                uses=item["uses"],
                state=state,
                reused=done is not None and done.reused,
                reused_from=None if done is None else done.reused_from,
                outputs=outputs,
                privacy_class=None if done is None else done.privacy_class,
                evidence=None if done is None else done.evidence,
            )
        )
    return states


def execute(
    pipeline: Pipeline,
    setup: RunSetup,
    *,
    input_hashes: Mapping[str, str],
    jobs: Mapping[str, list[str]],
) -> None:
    """Run or copy every step, then write `pipeline.lock.json`.

    `jobs` is filled by the caller's `train` with the job ids of each step.
    """
    write_plan(pipeline, setup.run_dir)
    _, record = _walk(pipeline, setup, input_hashes, jobs)
    lock: dict[str, JsonValue] = {
        "pipeline": pipeline.canonical,
        "pipeline_hash": pipeline.pipeline_hash,
        "inputs": dict(input_hashes),
        "privacy_class": setup.privacy_class,
        "evidence": setup.evidence,
        "steps": record,
    }
    atomic_write_bytes(setup.run_dir / "pipeline.lock.json", canonical_json(lock))


def _hash_of(record: Mapping[str, JsonValue], ref: tuple[str, str]) -> JsonValue:
    step, port = ref
    entry = record[step]
    assert isinstance(entry, dict)  # noqa: S101 - written by `_walk`
    outputs = entry["outputs"]
    assert isinstance(outputs, dict)  # noqa: S101 - written by `_walk`
    return outputs[port]
