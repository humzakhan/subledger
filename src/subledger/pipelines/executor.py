"""Run the steps of a checked pipeline one after another, and write its lock file.

The executor cuts every table to the role of the port that reads it: train rows for `fit`, dev
rows for `tune`, and both without labels for `apply` (REQ-015-04).
"""

from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path

from subledger.backends.base import MANIFEST_FILE, verify_manifest
from subledger.backends.predictions import DevPrediction, write_dev_predictions
from subledger.backends.registry import load_predictor
from subledger.core.fsio import atomic_write_bytes
from subledger.core.ids import canonical_json, sha256_bytes, sha256_file
from subledger.core.types import JsonValue
from subledger.pipelines.checker import CheckedStep, Pipeline
from subledger.pipelines.types import (
    BlockContext,
    ChainStep,
    ChainValue,
    ModelSet,
    ModelValue,
    Record,
    Table,
    ThresholdValue,
    TrainJob,
    Use,
)

__all__ = ["RunSetup", "execute"]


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


def _view(table: Table, use: Use) -> Table:
    if use == "apply":
        return replace(table, records=tuple(replace(r, label=None) for r in table.records))
    split = "train" if use == "fit" else "dev"
    return replace(table, records=tuple(r for r in table.records if r.split == split))


def _inputs(step: CheckedStep, values: Mapping[tuple[str, str], object]) -> dict[str, object]:
    found: dict[str, object] = {}
    for port, ref in step.inputs.items():
        value = values[ref]
        use = step.block.descriptor.inputs[port].use
        found[port] = _view(value, use) if isinstance(value, Table) else value
    return found


def _apply(step: CheckedStep, inputs: Mapping[str, object]) -> dict[str, object]:
    """Call the apply function of the block, and remember it for the chain."""
    block = step.block
    assert block.apply is not None  # noqa: S101 - an apply block has `apply`
    [(table_port, table)] = [(p, v) for p, v in inputs.items() if isinstance(v, Table)]
    models = {p: v for p, v in inputs.items() if isinstance(v, ModelValue)}
    outputs = block.apply(
        step.config,
        {port: load_predictor(model.directory) for port, model in models.items()},
        [record.values for record in table.records],
    )
    records = tuple(
        Record(record.row_id, record.split, output, None)
        for record, output in zip(table.records, outputs, strict=True)
    )
    link = ChainStep(
        step.name, block, step.config, table_port, {p: m.name for p, m in models.items()}
    )
    recipe = None if table.recipe is None else (*table.recipe, link)
    members = {**table.members, **{model.name: model for model in models.values()}}
    [port] = block.descriptor.outputs
    return {port: Table(records, recipe, members)}


def _keep(run_dir: Path, step: str, port: str, value: object) -> JsonValue:
    """Write an output that is not a model artifact, and return its hash for the lock file."""
    if isinstance(value, ModelValue):
        return sha256_file(value.directory / MANIFEST_FILE)
    if isinstance(value, ModelSet):
        return {m.name: sha256_file(m.directory / MANIFEST_FILE) for m in value.models}
    if isinstance(value, ChainValue):
        verify_manifest(value.directory)
        return sha256_file(value.directory / MANIFEST_FILE)
    folder = run_dir / "steps" / step
    if isinstance(value, ThresholdValue):
        content = canonical_json(value.decision.model_dump())
        folder.mkdir(parents=True, exist_ok=True)
        atomic_write_bytes(folder / f"{port}.json", content)
        return sha256_bytes(content)
    assert isinstance(value, Table)  # noqa: S101 - the last type a block returns
    if not value.recipe:  # the rows of the source are the files under `inputs/`
        return None
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{port}.parquet"
    write_dev_predictions(  # the same columns, here for the train and dev rows
        path,
        [
            DevPrediction(r.row_id, str(r.values["label"]), float(str(r.values["confidence"])))
            for r in value.records
        ],
    )
    return sha256_file(path)


def execute(
    pipeline: Pipeline,
    setup: RunSetup,
    *,
    input_hashes: Mapping[str, str],
    jobs: Mapping[str, list[str]],
) -> None:
    """Run every step, then write `pipeline.lock.json`.

    `jobs` is filled by the caller's `train` with the job ids of each step.
    """
    values: dict[tuple[str, str], object] = {}
    record: dict[str, JsonValue] = {}
    for step in pipeline.steps:
        descriptor = step.block.descriptor
        inputs = _inputs(step, values)
        if descriptor.phase == "apply":
            outputs = _apply(step, inputs)
        else:
            assert step.block.run is not None  # noqa: S101 - every other block has `run`
            context = BlockContext(
                step=step.name,
                seed=pipeline.seed,
                label_field=setup.label_field,
                labels=setup.labels,
                max_accepted_error=setup.max_accepted_error,
                dataset_hash=setup.dataset_hash,
                rows=Table(setup.rows if descriptor.phase == "source" else ()),
                out_dir=setup.run_dir / "artifacts" / "chain",
                train=setup.train,
            )
            outputs = step.block.run(context, step.config, inputs)
        hashes: dict[str, JsonValue] = {}
        for port, value in outputs.items():
            values[step.name, port] = value
            hashes[port] = _keep(setup.run_dir, step.name, port, value)
        record[step.name] = {
            "uses": f"{descriptor.name}@{descriptor.version}",
            "inputs": {port: _hash_of(record, ref) for port, ref in sorted(step.inputs.items())},
            "outputs": hashes,
            "job_ids": list(jobs.get(step.name, [])),
        }
    lock: dict[str, JsonValue] = {
        "pipeline": pipeline.canonical,
        "pipeline_hash": pipeline.pipeline_hash,
        "inputs": dict(input_hashes),
        "steps": record,
    }
    atomic_write_bytes(setup.run_dir / "pipeline.lock.json", canonical_json(lock))


def _hash_of(record: Mapping[str, JsonValue], ref: tuple[str, str]) -> JsonValue:
    step, port = ref
    entry = record[step]
    assert isinstance(entry, dict)  # noqa: S101 - written by `execute`
    outputs = entry["outputs"]
    assert isinstance(outputs, dict)  # noqa: S101 - written by `execute`
    return outputs[port]
