"""The body of a detached torch worker: argv `ROOT HANDLE REGISTRY CACHE`, `JobSpec` on stdin.

It holds the job lock, checks the data files and the weights, trains, predicts the dev rows,
writes the artifacts and their manifest to `output_dir` and records how the job ended. It reads
the train and dev files of the job and no other data. Its logs hold counts and numbers only, and
a failure prints the stack frames without the message, which could hold row text.

One job at a time uses a device: the worker holds the device lock while it trains, and its job
is `queued` until then. A job that does not fit the VRAM limit fails as `insufficient_vram` and
leaves no output.
"""

import gc
import math
import os
import sys
import traceback
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from subledger.backends.base import (
    MANIFEST_FILE,
    ArtifactFile,
    ArtifactManifest,
    JobSpec,
    resolve_output_dir,
)
from subledger.backends.local_cpu import jobfiles
from subledger.backends.predictions import (
    DEV_PREDICTIONS_FILE,
    DevPrediction,
    write_dev_predictions,
)
from subledger.backends.proc import hold_lock
from subledger.backends.rows import LabelledRow, read_rows
from subledger.backends.torch_common.backend import QUEUED_FILE, job_directory
from subledger.backends.torch_common.device import (
    compute_dtype,
    device_lock_path,
    limit_vram,
    make_deterministic,
)
from subledger.backends.torch_common.lineage import record_environment
from subledger.backends.torch_common.method import CONFIG_FILE, Method, TrainJob, read_config
from subledger.backends.torch_common.ml import load_ml
from subledger.backends.torch_common.params import EmbeddingParams, Settings, load_settings
from subledger.backends.torch_common.weights import ModelSource
from subledger.core import SubledgerError, atomic_write_bytes, canonical_json, sha256_file
from subledger.registry.models import ModelEntry

__all__ = ["run_worker"]

# A status probe may hold the lock for an instant, so the worker waits for it.
_LOCK_WAIT_SECONDS: Final = 5.0
_NO_VRAM: Final = "insufficient_vram"


def run_worker(
    argv: Sequence[str], *, backend: str, methods: Mapping[str, Method], device: str
) -> int:
    """Run one job of `backend` on the torch device `device`. Return the exit code."""
    project_root, handle_id = Path(argv[0]), argv[1]
    source = ModelSource(*(Path(path) if path else None for path in argv[2:4]))
    directory = job_directory(project_root, backend, handle_id)
    with hold_lock(directory / jobfiles.LOCK_FILE, wait_seconds=_LOCK_WAIT_SECONDS) as taken:
        if not taken:
            return 1
        (directory / QUEUED_FILE).touch()  # before `started`, so no status goes back to `queued`
        jobfiles.write_started(directory, os.getpid())
        if (directory / jobfiles.CANCEL_FILE).exists():
            return 0  # cancelled while this process was starting
        try:
            spec = JobSpec.model_validate_json(sys.stdin.buffer.read())
            jobfiles.append_log(directory, f"started method={spec.method}")
            runner = _Runner(methods[spec.method], source, device)
            with hold_lock(device_lock_path(device), wait_seconds=math.inf):
                (directory / QUEUED_FILE).unlink()
                try:
                    done = _train(project_root, spec, directory, runner)
                finally:
                    _release(device)  # before the next job reads the free VRAM
        except SubledgerError as err:
            done = jobfiles.Done(state="failed", message=err.code.value)
        except Exception as err:  # noqa: BLE001 - SPEC-009 1.4: `status` reports the class
            traceback.print_tb(err.__traceback__, file=sys.stderr)
            done = jobfiles.Done(state="failed", message=type(err).__name__)
        jobfiles.append_log(directory, f"state={done.state}")
        jobfiles.write_done(directory, done)
    return 0


@dataclass(frozen=True, slots=True)
class _Runner:
    """What trains the job: the method, where its weights come from and the torch device."""

    method: Method
    source: ModelSource
    device: str


def _release(device: str) -> None:
    """Give the cached GPU memory back."""
    gc.collect()
    if device == "cuda":
        load_ml("torch").cuda.empty_cache()


def _fits(
    entry: ModelEntry, method: Method, device: str, directory: Path, settings: Settings
) -> bool:
    """Cap the VRAM of a CUDA job, and say whether the weights fit the cap."""
    if device != "cuda":
        return True
    cap_mb = limit_vram() // 2**20
    widest = max(entry.memory_mb.values(), default=0)  # for a column the registry lacks
    params = settings.params
    dtype = params.encoder_dtype if isinstance(params, EmbeddingParams) else compute_dtype(device)
    needed_mb = entry.memory_mb.get(method.quant(entry, dtype), widest)
    jobfiles.append_log(directory, f"vram_cap_mb={cap_mb} weights_mb={needed_mb}")
    return needed_mb <= cap_mb


def _remove_outputs(out_dir: Path, method: Method) -> None:
    for name in (*method.files, CONFIG_FILE, DEV_PREDICTIONS_FILE, MANIFEST_FILE):
        (out_dir / name).unlink(missing_ok=True)
    if not any(out_dir.iterdir()):
        out_dir.rmdir()


def _train(project_root: Path, spec: JobSpec, directory: Path, runner: _Runner) -> jobfiles.Done:
    method, source, device = runner.method, runner.source, runner.device
    inputs = ((spec.train_path, spec.train_sha256), (spec.dev_path, spec.dev_sha256))
    if any(sha256_file(project_root / path) != expected for path, expected in inputs):
        return jobfiles.Done(state="failed", message="dataset_hash_mismatch")
    settings = load_settings(spec)
    label_field = settings.params.label_field
    train = read_rows(project_root / spec.train_path, label_field, settings.labels)
    dev = read_rows(project_root / spec.dev_path, label_field, settings.labels)
    if not train:
        return jobfiles.Done(state="failed", message="empty_train_file")
    jobfiles.append_log(directory, f"rows n_train={len(train)} n_dev={len(dev)}")
    entry = source.entry(spec.base_model)
    params = settings.params
    if (
        isinstance(params, EmbeddingParams)
        and params.encoder_revision is not None
        and params.encoder_revision != entry.revision
    ):
        return jobfiles.Done(state="failed", message="encoder_revision_mismatch")
    weights = source.verified(entry)
    make_deterministic(device)
    if not _fits(weights.entry, method, device, directory, settings):
        return jobfiles.Done(state="failed", message=_NO_VRAM)
    out_dir = resolve_output_dir(project_root, spec.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    job = TrainJob(
        settings,
        weights,
        train,
        out_dir,
        device,
        spec.seed,
        log=lambda line: jobfiles.append_log(directory, line),
    )
    try:
        seeds, classified = _fit_and_predict(method, job, dev)
    except load_ml("torch").cuda.OutOfMemoryError:
        _remove_outputs(out_dir, method)
        return jobfiles.Done(state="failed", message=_NO_VRAM)
    predictions: list[DevPrediction] = []
    outcomes: list[tuple[float, bool]] = []
    for row, (label, confidence) in zip(dev, classified, strict=True):
        predictions.append(DevPrediction(row.row_id, label, confidence))
        outcomes.append((confidence, label == row.label))
    write_dev_predictions(out_dir / DEV_PREDICTIONS_FILE, predictions)
    if device == "cuda":
        peak = load_ml("torch").cuda.max_memory_reserved() // 2**20
        jobfiles.append_log(directory, f"peak_vram_mb={peak}")
    environment = record_environment(device, method.libraries)
    names = sorted([*method.files, CONFIG_FILE, DEV_PREDICTIONS_FILE])
    manifest = ArtifactManifest(
        format_version=1,
        files=[
            ArtifactFile(
                path=name,
                sha256=sha256_file(out_dir / name),
                bytes=(out_dir / name).stat().st_size,
            )
            for name in names
        ],
        base_model=spec.base_model,
        method=spec.method,
        adapter_format="safetensors",
        predictor=spec.backend,
        library_versions=environment.library_versions,
        gpu_name=environment.gpu_name,
        driver_version=environment.driver_version,
        seeds={"seed": spec.seed, **seeds},
        label_field=label_field,
        labels=settings.labels,
        trained_on={
            "dataset_hash": spec.dataset_hash,
            "n_train": len(train),
            "n_dev": len(dev),
            "dev_correct": sum(correct for _, correct in outcomes),
        },
    )
    atomic_write_bytes(out_dir / MANIFEST_FILE, canonical_json(manifest.model_dump(mode="json")))
    return jobfiles.Done(state="succeeded", dev=outcomes)


def _fit_and_predict(
    method: Method, job: TrainJob, dev: Sequence[LabelledRow]
) -> tuple[dict[str, int], list[tuple[str, float]]]:
    """Train, then load the saved model as a predictor does and classify the dev rows."""
    seeds = method.train(job)
    _release(job.device)  # drops the training model before the trained one is loaded
    classifier = method.load(job.out_dir, read_config(job.out_dir), job.weights, job.device)
    return seeds, classifier.classify([row.inputs for row in dev])
