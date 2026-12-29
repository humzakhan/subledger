"""The worker loop that runs one job, and the two ways to start it (SPEC-008 section 1.6).

`run_worker` holds `worker.lock` for as long as it runs and beats `heartbeat.json` from a thread,
so a long backend call does not look like a lost worker. It stops at the `cancel` marker (or the
`stop` event, which `jobs.worker` sets on SIGTERM). One training job at a time runs on a machine:
a local job waits, `queued`, for an exclusive lock that the operating system releases however
its holder ends.
"""

import contextlib
import os
import sys
import threading
import time
from collections.abc import Generator
from pathlib import Path
from typing import Final, Protocol

from subledger.backends.base import BackendProtocol, JobHandle, JobStatus, verify_manifest
from subledger.backends.predictions import DEV_PREDICTIONS_FILE
from subledger.backends.proc import hold_lock, spawn_detached
from subledger.core import ErrorCode, SubledgerError, atomic_write_bytes
from subledger.jobs import store
from subledger.jobs.events import CostDraft, LogDraft, ProgressDraft
from subledger.jobs.models import TERMINAL_JOB_STATES, JobRecord, JobState
from subledger.storage.binding import user_data_dir
from subledger.storage.fsperm import safe_segment
from subledger.storage.project import Project, ProjectPaths

__all__ = [
    "WORKER_POLL_MS",
    "InlineRunner",
    "JobRunner",
    "SubprocessRunner",
    "beating",
    "failure_reason",
    "run_worker",
]

WORKER_POLL_MS: Final = 1000
_WORKER_MODULE: Final = "subledger.jobs.worker"
_LOCK_WAIT_SECONDS: Final = 5.0
# Fixed, whatever the poll interval: `refresh` allows thirty of these to go missing.
_HEARTBEAT_SECONDS: Final = WORKER_POLL_MS / 1000
# The backend messages that are kept as the reason: known codes, and the exception classes the
# local worker reports. Anything else may quote a row, so it becomes `_UNKNOWN_REASON`.
_BACKEND_REASONS: Final = frozenset(
    {
        "dataset_hash_mismatch",
        "empty_train_file",
        "injected_failure",
        "one_class_train",
        "worker_died",
        "MemoryError",
        "OSError",
        "SubledgerError",
        "ValueError",
    }
)
_UNKNOWN_REASON: Final = "backend_failed"
_HASH_MISMATCH: Final = "artifact_hash_mismatch"
_NO_PREDICTIONS: Final = "dev_predictions_missing"


class JobRunner(Protocol):
    def start(self, project_root: Path, job_id: str) -> int | None:
        """Start the worker of a job. Return its process id, or None when it ran inline."""
        ...


class InlineRunner:
    """Run the worker in the calling process. For tests and tiny local runs only."""

    def __init__(self, backend: BackendProtocol, *, poll_interval_ms: int = WORKER_POLL_MS) -> None:
        self._backend = backend
        self._poll = poll_interval_ms

    def start(self, project_root: Path, job_id: str) -> int | None:
        project = Project.open(project_root)
        run_worker(project, job_id, self._backend, poll_interval_ms=self._poll)
        return None


class SubprocessRunner:
    """Start `python -m subledger.jobs.worker` as a new, detached process."""

    def start(self, project_root: Path, job_id: str) -> int | None:
        root = project_root.resolve()
        directory = ProjectPaths(root).job_dir(job_id)
        # `-P`: the working directory, which may be the project, never supplies modules.
        argv = [sys.executable, "-P", "-m", _WORKER_MODULE]
        process = spawn_detached(
            [*argv, "--project", str(root), "--job", job_id],
            log_path=directory / store.WORKER_LOG_FILE,
        )
        # Reaped here, so that a long-lived caller such as the MCP server collects no zombies.
        threading.Thread(target=process.wait, daemon=True).start()
        return process.pid


def failure_reason(err: Exception) -> str:
    """The exception class, and the code of a `SubledgerError`. Never its message (REQ-008-23)."""
    if isinstance(err, SubledgerError):
        return f"{type(err).__name__}:{err.code.value}"
    return type(err).__name__


@contextlib.contextmanager
def beating(directory: Path) -> Generator[None]:
    """Beat `heartbeat.json` of `directory` from a thread for the length of the block."""
    done = threading.Event()

    def beat() -> None:
        while not done.wait(_HEARTBEAT_SECONDS):
            with contextlib.suppress(OSError):  # a missed beat is made up by the next one
                store.write_beat(directory, os.getpid())

    store.write_beat(directory, os.getpid())
    thread = threading.Thread(target=beat, daemon=True)
    thread.start()
    try:
        yield
    finally:
        done.set()
        thread.join()


class _Supervisor:
    """Drive one job from `queued` to a terminal state."""

    def __init__(
        self,
        job: store.Job,
        backend: BackendProtocol,
        poll_seconds: float,
        stop: threading.Event,
    ) -> None:
        self._job = job
        self._backend = backend
        self._poll = poll_seconds
        self._stop = stop
        self._handle: JobHandle | None = None
        self._cancelling = False

    def _cancel_wanted(self) -> bool:
        return self._stop.is_set() or (self._job.directory / store.CANCEL_FILE).exists()

    def _ended(self) -> bool:
        """True when another process ended the job: a cancel, or a `refresh` that lost us."""
        with self._job.writer().locked() as log:
            event = log.last_state(self._job.job_id)
        return event is not None and event.state in TERMINAL_JOB_STATES

    @contextlib.contextmanager
    def _training_slot(self) -> Generator[bool]:
        """Wait for the machine's training lock. Yield False if the job was stopped first."""
        if self._backend.capabilities().data_leaves_machine:
            yield True
            return
        path = user_data_dir() / "training.lock"
        path.parent.mkdir(parents=True, exist_ok=True)
        while not (self._cancel_wanted() or self._ended()):
            with hold_lock(path) as taken:
                if taken:
                    yield True
                    return
            time.sleep(self._poll)
        yield False

    def run(self) -> None:
        try:
            with self._training_slot() as free:
                if free and not (self._cancel_wanted() or self._ended()):
                    self._train()
                elif self._cancel_wanted():
                    store.move(self._job, JobState.CANCELLED)
        except Exception as err:  # noqa: BLE001 - backend errors end at the worker (REQ-008-25)
            self._stop_backend()
            store.move(self._job, JobState.FAILED, reason=failure_reason(err))

    def _stop_backend(self) -> None:
        if self._handle is not None:
            # The job ends whatever the backend says about stopping it.
            with contextlib.suppress(Exception):
                self._backend.cancel(self._handle)

    def _train(self) -> None:
        handle = self._backend.submit(self._job.spec)
        self._handle = handle
        store.update(self._job, handle=handle.handle_id)
        offset, cost = 0, 0
        progress: tuple[int, int | None] | None = None
        while not self._ended():
            if not self._cancelling and self._cancel_wanted():
                self._cancelling = True
                store.move(self._job, JobState.CANCELLING)
                self._backend.cancel(handle)
            status = self._backend.status(handle)
            offset = self._log(handle, offset)
            if status.progress is not None and status.progress != progress:
                progress = status.progress
                self._report_progress(progress)
            if status.cost_micro_usd is not None and status.cost_micro_usd != cost:
                cost = status.cost_micro_usd
                self._report_cost(cost)
            if status.state in ("succeeded", "failed", "cancelled"):
                self._finish(handle, status)
                return
            if status.state == "running" and not self._cancelling:
                store.move(self._job, JobState.RUNNING)
            time.sleep(self._poll)
        self._stop_backend()

    def _log(self, handle: JobHandle, offset: int) -> int:
        chunk = self._backend.logs(handle, offset)
        if chunk.lines:
            self._job.writer().extend(
                [
                    LogDraft(
                        run_id=self._job.spec.run_id,
                        job_id=self._job.job_id,
                        level="info",
                        message=line,
                        source="backend",
                    )
                    for line in chunk.lines
                ]
            )
        if chunk.next_offset != offset:
            store.update(self._job, last_log_offset=chunk.next_offset)
        return chunk.next_offset

    def _report_progress(self, progress: tuple[int, int | None]) -> None:
        store.update(self._job, last_progress=progress)
        self._job.writer().append(
            ProgressDraft(
                run_id=self._job.spec.run_id,
                job_id=self._job.job_id,
                done=progress[0],
                total=progress[1],
                unit="steps",
            )
        )

    def _report_cost(self, cost: int) -> None:
        store.update(self._job, last_cost_micro_usd=cost)
        self._job.writer().append(
            CostDraft(
                run_id=self._job.spec.run_id,
                job_id=self._job.job_id,
                reserved_micro_usd=0,
                spent_micro_usd=cost,
                cap_micro_usd=self._job.spec.budget_cap_micro_usd,
            )
        )

    def _finish(self, handle: JobHandle, status: JobStatus) -> None:
        if status.state == "cancelled":
            store.move(self._job, JobState.CANCELLED)
        elif status.state == "failed":
            message = status.message or ""
            reason = message if message in _BACKEND_REASONS else _UNKNOWN_REASON
            store.move(self._job, JobState.FAILED, reason=reason)
        else:
            try:
                self._collect(handle)
            except SubledgerError as err:
                if err.message not in (_HASH_MISMATCH, _NO_PREDICTIONS):
                    raise
                store.move(self._job, JobState.FAILED, reason=err.message)
            else:
                store.move(self._job, JobState.SUCCEEDED)

    def _collect(self, handle: JobHandle) -> None:
        """Fetch and verify the artifacts, and copy the dev predictions to the run."""
        # Fetch into the folder the step declared, not the method: a blend's second member has
        # folder `blend_second` while its method is a model method, and two members that share a
        # method would otherwise collide (SPEC-017 section 1.5).
        folder = Path(self._job.spec.output_dir).name or safe_segment(self._job.spec.method)
        artifacts = self._job.run_dir / "artifacts" / safe_segment(folder)
        self._backend.fetch_artifacts(handle, artifacts)
        manifest = verify_manifest(artifacts)
        if all(entry.path != DEV_PREDICTIONS_FILE for entry in manifest.files):
            raise SubledgerError(ErrorCode.E_VALIDATION, _NO_PREDICTIONS)
        target = self._job.run_dir / "predictions.parquet"
        atomic_write_bytes(target, (artifacts / DEV_PREDICTIONS_FILE).read_bytes())
        store.update(self._job, artifacts_fetched=True)


def run_worker(
    project: Project,
    job_id: str,
    backend: BackendProtocol,
    *,
    poll_interval_ms: int = WORKER_POLL_MS,
    stop: threading.Event | None = None,
) -> JobRecord:
    """Run a submitted job to a terminal state and return its record."""
    job = store.load_job(project, job_id)
    seconds = poll_interval_ms / 1000
    with hold_lock(
        job.directory / store.WORKER_LOCK_FILE, wait_seconds=_LOCK_WAIT_SECONDS
    ) as taken:
        if taken:  # else another worker has this job
            # Beat before asking for the event lock: a reader that polls can hold it a long time.
            with beating(job.directory):
                with job.writer().locked() as log:
                    state = store.read_record(job, log).state
                if state not in TERMINAL_JOB_STATES:
                    _Supervisor(job, backend, seconds, stop or threading.Event()).run()
    with job.writer().locked() as log:
        return store.read_record(job, log)
