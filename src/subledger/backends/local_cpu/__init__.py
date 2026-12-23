"""The `local-cpu` backend: each job trains in a detached worker (SPEC-009 1.4, ADR-015).

Params (all strings unless noted): `text_fields` (comma-separated), `label_field`, `labels_json`,
`payee_field`, `max_accepted_error`; for `tfidf_logreg` also the ints `n_features_log2`,
`ngram_max`, `c_milli` and `max_iter`.

`submit` returns once the worker runs. The job state lives under the project root, so any backend
instance, in any process, can use the handle. A failed job reports `failed` with a reason
(`dataset_hash_mismatch`, `worker_died`) or the exception class as `message`.
"""

import contextlib
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Final

from subledger.backends.base import (
    DECISION_FILE,
    MANIFEST_FILE,
    MAX_PARAMS,
    ArtifactFile,
    ArtifactManifest,
    Capabilities,
    CostEstimate,
    JobHandle,
    JobSpec,
    JobStatus,
    LogChunk,
    job_spec_id,
    resolve_output_dir,
)
from subledger.backends.local_cpu import jobfiles
from subledger.backends.local_cpu.params import load_settings
from subledger.backends.local_cpu.predictor import MODEL_FILES
from subledger.backends.predictions import DEV_PREDICTIONS_FILE
from subledger.backends.proc import is_locked, spawn_detached, terminate_tree
from subledger.backends.threshold import Decision, decide, select_threshold
from subledger.core import (
    ErrorCode,
    SubledgerError,
    atomic_write_bytes,
    canonical_json,
    sha256_file,
)

__all__ = ["BACKEND_NAME", "METHODS", "LocalCpuBackend"]

BACKEND_NAME: Final = "local-cpu"
METHODS: Final = ("majority", "keyword_rules", "payee_lookup", "tfidf_logreg")
_VERSION: Final = "1"
_HANDLE_ID = re.compile(r"lc_[0-9a-f]{16}")
_WORKER_MODULE: Final = "subledger.backends.local_cpu.worker"
_INSTALL_TRAIN: Final = 'pip install "subledger[train]"'
# Single-thread math, set before the worker loads a numeric library (REQ-009-12).
_THREADS: Final = dict.fromkeys(("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"), "1")
_START_SECONDS: Final = 60.0
_STOP_SECONDS: Final = 30.0
_POLL_SECONDS: Final = 0.01


def _has_sklearn() -> bool:
    """Look for the package without importing it."""
    return importlib.util.find_spec("sklearn") is not None


class LocalCpuBackend:
    def __init__(self, project_root: Path) -> None:
        self._root = project_root
        self._processes: dict[str, subprocess.Popen[bytes]] = {}

    def capabilities(self) -> Capabilities:
        ready = _has_sklearn()
        return Capabilities(
            name=BACKEND_NAME,
            version=_VERSION,
            data_leaves_machine=False,
            requires_network=False,
            methods=list(METHODS),
            hardware=["cpu"],
            max_params=MAX_PARAMS,
            supports_cancel=True,
            supports_logs=True,
            ready=ready,
            not_ready_reason=None if ready else _INSTALL_TRAIN,
        )

    def estimate(self, job: JobSpec) -> CostEstimate:
        return CostEstimate(
            quote_micro_usd=0, confidence="exact", basis="local cpu, no vendor cost"
        )

    def submit(self, job: JobSpec) -> JobHandle:
        resolve_output_dir(self._root, job.output_dir)  # first: a refusal writes nothing
        if job.method not in METHODS:
            raise SubledgerError(ErrorCode.E_VALIDATION, "Unknown training method.")
        load_settings(job)
        if not _has_sklearn():
            raise SubledgerError(
                ErrorCode.E_BACKEND_UNAVAILABLE,
                "The train extra is not installed.",
                _INSTALL_TRAIN,
            )
        if self.estimate(job).quote_micro_usd > job.budget_cap_micro_usd:
            raise SubledgerError(
                ErrorCode.E_BUDGET_WOULD_EXCEED, "The quote is above the budget cap."
            )
        handle = JobHandle(backend=BACKEND_NAME, handle_id="lc_" + job_spec_id(job)[3:])
        directory = jobfiles.job_dir(self._root, handle.handle_id)
        if is_locked(directory / jobfiles.LOCK_FILE):
            return handle  # this exact job is already training
        if directory.exists():
            shutil.rmtree(directory)
        directory.mkdir(parents=True)
        jobfiles.write_spec(directory, job)
        self._start(handle, directory)
        return handle

    def status(self, handle: JobHandle) -> JobStatus:
        directory, _ = self._job(handle)
        # The lock is read first: a worker writes `done.json` before it lets go.
        alive = is_locked(directory / jobfiles.LOCK_FILE)
        done = jobfiles.read_done(directory)
        if done is not None:
            state, message = done.state, done.message
        elif alive:
            state, message = "running", None
        elif (directory / jobfiles.CANCEL_FILE).exists():
            state, message = "cancelled", None
        else:
            state, message = "failed", "worker_died"
        if not alive:
            self._reap(handle.handle_id)
        return JobStatus(state=state, progress=None, cost_micro_usd=0, message=message)

    def logs(self, handle: JobHandle, offset: int = 0) -> LogChunk:
        directory, _ = self._job(handle)
        lines = jobfiles.read_log(directory)
        start = max(offset, 0)
        return LogChunk(lines=lines[start:], next_offset=max(start, len(lines)))

    def cancel(self, handle: JobHandle) -> None:
        directory, _ = self._job(handle)
        lock = directory / jobfiles.LOCK_FILE
        # A job without a live worker has ended: cancelling it must not change how it ended.
        if not is_locked(lock) or jobfiles.read_done(directory) is not None:
            self._reap(handle.handle_id)
            return
        (directory / jobfiles.CANCEL_FILE).touch()
        started = jobfiles.read_started(directory)
        # The held lock proves that the recorded process id is still this job's worker.
        if started is not None and is_locked(lock):
            terminate_tree(started.pid, is_running=lambda: is_locked(lock))
            deadline = time.monotonic() + _STOP_SECONDS
            while is_locked(lock):
                if time.monotonic() > deadline:
                    raise SubledgerError(
                        ErrorCode.E_BACKEND_UNAVAILABLE, "The worker did not stop."
                    )
                time.sleep(_POLL_SECONDS)
        self._reap(handle.handle_id)

    def fetch_artifacts(self, handle: JobHandle, dest: Path) -> ArtifactManifest:
        state = self.status(handle)
        if state.state in ("queued", "running"):
            raise SubledgerError(ErrorCode.E_JOB_NOT_FINISHED, "The job has not finished.")
        if state.state == "cancelled":
            raise SubledgerError(ErrorCode.E_JOB_CANCELLED, "The job was cancelled.")
        directory, spec = self._job(handle)
        done = jobfiles.read_done(directory)
        if done is None or done.state == "failed":
            raise SubledgerError(ErrorCode.E_JOB_FAILED, f"The job failed: {state.message}.")
        settings = load_settings(spec)
        source = resolve_output_dir(self._root, spec.output_dir)
        dest.mkdir(parents=True, exist_ok=True)
        names = [*MODEL_FILES[spec.method], DEV_PREDICTIONS_FILE]
        if source != dest.resolve():
            for name in names:
                shutil.copyfile(source / name, dest / name)
        _write_decision(settings.params.max_accepted_error, done.dev, dest)
        files = [
            ArtifactFile(
                path=name, sha256=sha256_file(dest / name), bytes=(dest / name).stat().st_size
            )
            for name in sorted([*names, DECISION_FILE])
        ]
        manifest = ArtifactManifest(
            format_version=1,
            files=files,
            base_model=spec.base_model,
            method=spec.method,
            adapter_format="safetensors" if spec.method == "tfidf_logreg" else "json",
            predictor=BACKEND_NAME,
            label_field=settings.params.label_field,
            labels=settings.labels,
            trained_on={
                "dataset_hash": spec.dataset_hash,
                "n_train": done.n_train,
                "n_dev": len(done.dev),
                "dev_correct": sum(correct for _, correct in done.dev),
            },
        )
        atomic_write_bytes(dest / MANIFEST_FILE, canonical_json(manifest.model_dump(mode="json")))
        return manifest

    def _start(self, handle: JobHandle, directory: Path) -> None:
        """Start the worker and return once it holds the lock, or has ended."""
        root = str(self._root.resolve())
        # `-P`: the working directory, which may be the project, never supplies modules.
        process = spawn_detached(
            [sys.executable, "-P", "-m", _WORKER_MODULE, root, handle.handle_id],
            log_path=directory / jobfiles.WORKER_LOG_FILE,
            env={**os.environ, **_THREADS},
        )
        self._processes[handle.handle_id] = process
        deadline = time.monotonic() + _START_SECONDS
        while jobfiles.read_started(directory) is None and process.poll() is None:
            if time.monotonic() > deadline:
                terminate_tree(process.pid, is_running=lambda: process.poll() is None)
                raise SubledgerError(
                    ErrorCode.E_BACKEND_UNAVAILABLE, "The training worker did not start."
                )
            time.sleep(_POLL_SECONDS)

    def _reap(self, handle_id: str) -> None:
        """Collect an ended worker that this instance started."""
        process = self._processes.get(handle_id)
        if process is not None:
            with contextlib.suppress(subprocess.TimeoutExpired):
                process.wait(timeout=_STOP_SECONDS)
            del self._processes[handle_id]

    def _job(self, handle: JobHandle) -> tuple[Path, JobSpec]:
        """Return the directory and spec of a known job, else raise `E_JOB_NOT_FOUND`."""
        # The pattern keeps a made-up handle id from naming a path.
        if handle.backend == BACKEND_NAME and _HANDLE_ID.fullmatch(handle.handle_id):
            directory = jobfiles.job_dir(self._root, handle.handle_id)
            spec = jobfiles.read_spec(directory)
            if spec is not None:
                return directory, spec
        raise SubledgerError(ErrorCode.E_JOB_NOT_FOUND, "No job has this handle.")


def _write_decision(max_accepted_error: str, dev: list[tuple[float, bool]], dest: Path) -> None:
    threshold = select_threshold(dev, max_accepted_error)
    accepted = [correct for confidence, correct in dev if decide(confidence, threshold)]
    decision = Decision(
        threshold=threshold,
        max_accepted_error=max_accepted_error,
        n_dev=len(dev),
        dev_accepted=len(accepted),
        dev_errors=accepted.count(False),
    )
    atomic_write_bytes(dest / DECISION_FILE, canonical_json(decision.model_dump()))
