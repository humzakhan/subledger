"""The job lifecycle of a torch backend: each job trains in a detached worker (SPEC-009 1.4).

The state of a job is the directory `.subledger/backends/<backend>/<handle>`, in the files of
`local_cpu.jobfiles`, so any backend instance, in any process, can use a handle.

Params: the keys of `torch_common.params.Params`, or of `PairParams` for `pair_reranker`.
"""

import contextlib
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar, Final, Literal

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
    verify_manifest,
)
from subledger.backends.local_cpu import jobfiles
from subledger.backends.proc import is_locked, spawn_detached, terminate_tree
from subledger.backends.threshold import Decision, decide, select_threshold
from subledger.backends.torch_common.device import CUBLAS_ENV
from subledger.backends.torch_common.method import USE_ANOTHER_METHOD, Method
from subledger.backends.torch_common.ml import OFFLINE_ENV
from subledger.backends.torch_common.params import load_settings
from subledger.backends.torch_common.weights import ModelSource
from subledger.core import (
    ErrorCode,
    SubledgerError,
    atomic_write_bytes,
    canonical_json,
    sha256_file,
)

__all__ = ["QUEUED_FILE", "TorchBackend", "job_directory"]

# Present while the worker waits for the device lock.
QUEUED_FILE: Final = "queued"

_VERSION: Final = "1"
_START_SECONDS: Final = 60.0
_STOP_SECONDS: Final = 30.0
_POLL_SECONDS: Final = 0.01
_WORKER_ENV: Final = {**OFFLINE_ENV, **CUBLAS_ENV}


def job_directory(project_root: Path, backend: str, handle_id: str) -> Path:
    return project_root / ".subledger" / "backends" / backend / handle_id


class TorchBackend:
    """A backend that runs torch methods on this machine.

    A subclass names itself and its worker module, and says whether the machine can run a job.
    """

    name: ClassVar[str]
    hardware: ClassVar[tuple[Literal["cpu", "mlx", "cuda"], ...]]
    handle_prefix: ClassVar[str]
    worker_module: ClassVar[str]
    methods: ClassVar[Mapping[str, Method]]

    def __init__(
        self,
        project_root: Path,
        *,
        registry_path: Path | None = None,
        cache_dir: Path | None = None,
    ) -> None:
        self._root = project_root
        self._source = ModelSource(registry_path, cache_dir)
        self._processes: dict[str, subprocess.Popen[bytes]] = {}

    def not_ready_reason(self) -> str | None:
        """Why this machine cannot run a job, or None when it can."""
        raise NotImplementedError

    def unavailable_methods(self) -> Mapping[str, str]:
        """The methods a ready machine still cannot run, each with the reason."""
        return {}

    def capabilities(self) -> Capabilities:
        reason = self.not_ready_reason()
        unavailable = self.unavailable_methods()
        return Capabilities(
            name=self.name,
            version=_VERSION,
            data_leaves_machine=False,
            requires_network=False,
            methods=[name for name in self.methods if name not in unavailable],
            hardware=list(self.hardware),
            max_params=MAX_PARAMS,
            supports_cancel=True,
            supports_logs=True,
            ready=reason is None,
            not_ready_reason=reason,
        )

    def estimate(self, job: JobSpec) -> CostEstimate:
        return CostEstimate(
            quote_micro_usd=0, confidence="exact", basis="this machine, no vendor cost"
        )

    def submit(self, job: JobSpec) -> JobHandle:
        resolve_output_dir(self._root, job.output_dir)  # first: a refusal writes nothing
        method = self.methods.get(job.method)
        if method is None:
            raise SubledgerError(ErrorCode.E_VALIDATION, "Unknown training method.")
        settings = load_settings(job)
        entry = self._source.entry(job.base_model)
        if entry.kind is not method.kind or method.family not in (None, entry.family):
            raise SubledgerError(
                ErrorCode.E_VALIDATION, f"{job.method} cannot train on {entry.id}."
            )
        reason = self.not_ready_reason()
        if reason is not None:
            raise SubledgerError(
                ErrorCode.E_BACKEND_UNAVAILABLE, f"{self.name} is not ready.", reason
            )
        refusal = self.unavailable_methods().get(job.method)
        if refusal is not None:
            raise SubledgerError(ErrorCode.E_BACKEND_UNAVAILABLE, refusal, USE_ANOTHER_METHOD)
        self._source.present(entry)  # the worker checks the hashes
        if self.estimate(job).quote_micro_usd > job.budget_cap_micro_usd:
            raise SubledgerError(
                ErrorCode.E_BUDGET_WOULD_EXCEED, "The quote is above the budget cap."
            )
        handle = JobHandle(backend=self.name, handle_id=self.handle_prefix + job_spec_id(job)[3:])
        directory = job_directory(self._root, self.name, handle.handle_id)
        if is_locked(directory / jobfiles.LOCK_FILE):
            return handle  # this exact job is already training
        if directory.exists():
            shutil.rmtree(directory)
        directory.mkdir(parents=True)
        record = jobfiles.Job(
            output_dir=job.output_dir, max_accepted_error=settings.params.max_accepted_error
        )
        jobfiles.write_job(directory, record)
        self._start(handle, directory, job)
        return handle

    def status(self, handle: JobHandle) -> JobStatus:
        directory, _ = self._job(handle)
        # The lock is read first: a worker writes `done.json` before it lets go.
        alive = is_locked(directory / jobfiles.LOCK_FILE)
        done = jobfiles.read_done(directory)
        if done is not None:
            state, message = done.state, done.message
        elif alive:
            queued = (directory / QUEUED_FILE).exists()
            state, message = "queued" if queued else "running", None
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
        deadline = time.monotonic() + _START_SECONDS
        # A job with `done.json`, or whose worker started and let go of the lock, has ended:
        # cancelling it must not change how it ended.
        while jobfiles.read_done(directory) is None:
            started = jobfiles.read_started(directory)
            if started is not None:
                if is_locked(lock):
                    (directory / jobfiles.CANCEL_FILE).touch()
                    self._stop(started.pid, lock)
                break
            # No worker yet. The marker makes one that is still starting stop before it trains.
            (directory / jobfiles.CANCEL_FILE).touch()
            if time.monotonic() > deadline:
                break  # no worker is coming
            time.sleep(_POLL_SECONDS)
        self._reap(handle.handle_id)

    def fetch_artifacts(self, handle: JobHandle, dest: Path) -> ArtifactManifest:
        state = self.status(handle)
        if state.state in ("queued", "running"):
            raise SubledgerError(ErrorCode.E_JOB_NOT_FINISHED, "The job has not finished.")
        if state.state == "cancelled":
            raise SubledgerError(ErrorCode.E_JOB_CANCELLED, "The job was cancelled.")
        directory, job = self._job(handle)
        done = jobfiles.read_done(directory)
        if done is None or done.state == "failed":
            raise SubledgerError(ErrorCode.E_JOB_FAILED, f"The job failed: {state.message}.")
        source = resolve_output_dir(self._root, job.output_dir)
        trained = verify_manifest(source)
        files = [entry for entry in trained.files if entry.path != DECISION_FILE]
        dest.mkdir(parents=True, exist_ok=True)
        if source != dest.resolve():
            for entry in files:
                shutil.copyfile(source / entry.path, dest / entry.path)
        _write_decision(job.max_accepted_error, done.dev, dest)
        decision = dest / DECISION_FILE
        files.append(
            ArtifactFile(
                path=DECISION_FILE, sha256=sha256_file(decision), bytes=decision.stat().st_size
            )
        )
        manifest = trained.model_copy(update={"files": sorted(files, key=lambda f: f.path)})
        atomic_write_bytes(dest / MANIFEST_FILE, canonical_json(manifest.model_dump(mode="json")))
        return manifest

    def _start(self, handle: JobHandle, directory: Path, job: JobSpec) -> None:
        """Start the worker and return once it holds the lock, or has ended."""
        paths = (self._source.registry_path, self._source.cache_dir)
        # `-P`: the working directory, which may be the project, never supplies modules.
        process = spawn_detached(
            [
                sys.executable,
                "-P",
                "-m",
                self.worker_module,
                str(self._root.resolve()),
                handle.handle_id,
                *("" if path is None else str(path.resolve()) for path in paths),
            ],
            log_path=directory / jobfiles.WORKER_LOG_FILE,
            env={**os.environ, **_WORKER_ENV},
            input_data=job.model_dump_json().encode("utf-8"),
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
        if jobfiles.read_started(directory) is None:
            # The worker ended before it could say anything. Record it, so `cancel` cannot.
            jobfiles.write_done(directory, jobfiles.Done(state="failed", message="worker_died"))

    def _stop(self, pid: int, lock: Path) -> None:
        """Kill the worker tree. The held lock proves that `pid` is still this job's worker."""
        terminate_tree(pid, is_running=lambda: is_locked(lock))
        deadline = time.monotonic() + _STOP_SECONDS
        while is_locked(lock):
            if time.monotonic() > deadline:
                raise SubledgerError(ErrorCode.E_BACKEND_UNAVAILABLE, "The worker did not stop.")
            time.sleep(_POLL_SECONDS)

    def _reap(self, handle_id: str) -> None:
        """Collect an ended worker that this instance started."""
        process = self._processes.get(handle_id)
        if process is not None:
            with contextlib.suppress(subprocess.TimeoutExpired):
                process.wait(timeout=_STOP_SECONDS)
            del self._processes[handle_id]

    def _job(self, handle: JobHandle) -> tuple[Path, jobfiles.Job]:
        """Return the directory and record of a known job, else raise `E_JOB_NOT_FOUND`."""
        # The pattern keeps a made-up handle id from naming a path.
        pattern = re.escape(self.handle_prefix) + r"[0-9a-f]{16}"
        if handle.backend == self.name and re.fullmatch(pattern, handle.handle_id):
            directory = job_directory(self._root, self.name, handle.handle_id)
            job = jobfiles.read_job(directory)
            if job is not None:
                return directory, job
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
