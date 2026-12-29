"""Submit, refresh, wait, cancel, list and follow jobs (SPEC-008 section 1.6).

Every function takes the project. The `idempotency_key` of `submit_job` and the budget ledger are
not built: with no paid backend every job quotes 0 (REQ-008-31).

A job takes the strictest class of its task, its run and its own spec (SPEC-015 section 1.10).
"""

import contextlib
import time
from collections.abc import Callable, Generator
from datetime import datetime, timedelta
from pathlib import Path
from typing import Final, Protocol

from subledger.backends.base import BackendProtocol, JobHandle
from subledger.backends.proc import is_locked, terminate_tree
from subledger.backends.registry import load_backend
from subledger.core import (
    Destination,
    DestinationKind,
    ErrorCode,
    ErrorItem,
    JsonValue,
    OpFailure,
    OpResult,
    SubledgerError,
    WarningItem,
    content_id,
    enforce_privacy,
    random_id,
    utc_now_iso,
)
from subledger.core.privacy import PrivacyPolicy, is_looser, stricter_policy
from subledger.jobs import store
from subledger.jobs.budget import reserve_amount
from subledger.jobs.events import Event, StateEvent, read_events
from subledger.jobs.models import (
    TERMINAL_JOB_STATES,
    JobData,
    JobRecord,
    JobState,
    SubmitPlan,
    SubmitRequest,
)
from subledger.jobs.runner import WORKER_POLL_MS, JobRunner, failure_reason
from subledger.storage.project import Project
from subledger.storage.runs import RunStore
from subledger.taskspec.loader import spec_hash
from subledger.taskspec.models import TaskSpec

__all__ = [
    "BackendLoader",
    "cancel_job",
    "follow_events",
    "is_stale",
    "list_jobs",
    "refresh",
    "submit_job",
    "wait_job",
]

_STALE_AFTER: Final = timedelta(milliseconds=max(10 * WORKER_POLL_MS, 30_000))
# A new job has no heartbeat until its worker has started, which can be slow on Windows.
_START_GRACE: Final = timedelta(seconds=120)
_CANCEL_GRACE_SECONDS: Final = 15.0
_CANCEL_POLL_SECONDS: Final = 0.05


class BackendLoader(Protocol):
    def __call__(self, name: str, *, project_root: Path) -> BackendProtocol: ...


def _mismatch() -> SubledgerError:
    return SubledgerError(
        ErrorCode.E_VALIDATION, "The job spec does not match the run and its task."
    )


def _check_spec(project: Project, request: SubmitRequest, task: TaskSpec) -> PrivacyPolicy:
    """Raise `E_VALIDATION` unless the spec is this task and run, with paths inside the project.

    The class of the spec may be stricter than that of the task and the run, never looser.
    Return the policy to enforce on the job.
    """
    spec = request.job_spec
    if (
        request.run_id != spec.run_id
        or spec.task != task.name
        or spec.task_spec_hash != spec_hash(task)
    ):
        raise _mismatch()
    record = RunStore(project).get(spec.run_id)
    policy = stricter_policy(task.privacy, record.config)
    if record.task != task.name or is_looser(spec.privacy_class, policy.privacy_class):
        raise _mismatch()
    root = project.root.resolve()
    for relative in (spec.train_path, spec.dev_path, spec.output_dir):
        if not (root / relative).resolve().is_relative_to(root):
            raise SubledgerError(ErrorCode.E_VALIDATION, "A job path is outside the project.")
    return stricter_policy(policy, {"privacy_class": spec.privacy_class})


def _current(job: store.Job) -> JobRecord:
    """Return the record the events give, with `state.json` and the index in step with it."""
    with job.writer().locked() as log:
        record = store.read_record(job, log)
    store.sync_index(record, job.project)
    return record


def submit_job(  # noqa: PLR0913 - the signature of SPEC-008 section 1.6
    project: Project,
    request: SubmitRequest,
    task: TaskSpec,
    backend: BackendProtocol,
    runner: JobRunner,
    *,
    dry_run: bool = False,
) -> OpResult[JobRecord | SubmitPlan]:
    """Check privacy and price, write the job, then start its worker.

    Nothing is written when the call is refused or is a dry run.
    """
    policy = _check_spec(project, request, task)
    spec = request.job_spec
    caps = backend.capabilities()
    enforce_privacy(
        policy,
        Destination(
            kind=DestinationKind.BACKEND,
            name=spec.backend,
            data_leaves_machine=caps.data_leaves_machine,
            requires_network=caps.requires_network,
        ),
    )
    if not caps.ready:
        raise SubledgerError(
            ErrorCode.E_BACKEND_UNAVAILABLE, "The backend is not ready.", caps.not_ready_reason
        )
    quote = backend.estimate(spec).quote_micro_usd
    if quote != 0:
        raise SubledgerError(ErrorCode.E_BUDGET_WOULD_EXCEED, "This version runs free jobs only.")
    reserve = reserve_amount(quote)
    if dry_run:
        plan = SubmitPlan(
            backend=spec.backend,
            quote_micro_usd=quote,
            reserve_micro_usd=reserve,
            allowed_micro_usd=spec.budget_cap_micro_usd,
            privacy="allowed",
        )
        return OpResult[JobRecord | SubmitPlan](data=plan, run_id=spec.run_id)

    key: dict[str, JsonValue] = {"spec": spec.model_dump(mode="json"), "nonce": random_id("n")}
    job = store.Job(project, content_id("job", key), spec)
    job.directory.mkdir(parents=True)
    store.write_file(job.directory / store.JOB_SPEC_FILE, spec.model_dump(mode="json"))
    created = utc_now_iso(store.now)
    data = JobData(
        job_id=job.job_id,
        run_id=spec.run_id,
        task=spec.task,
        backend=spec.backend,
        quote_micro_usd=quote,
        reserved_micro_usd=reserve,
        cap_micro_usd=spec.budget_cap_micro_usd,
        created_at=created,
        updated_at=created,
    )
    store.write_file(job.directory / store.STATE_FILE, data.model_dump(mode="json"))
    store.move(job, JobState.QUEUED)
    try:
        pid = runner.start(project.root, job.job_id)
    except OSError as err:
        store.move(job, JobState.FAILED, reason=failure_reason(err))
        raise SubledgerError(
            ErrorCode.E_BACKEND_UNAVAILABLE, "The job worker could not start."
        ) from err
    if pid is not None:
        store.update(job, worker_pid=pid)
    return OpResult[JobRecord | SubmitPlan](
        data=_current(job), run_id=spec.run_id, job_id=job.job_id
    )


def _backend_cancel(job: store.Job, record: JobRecord, load: BackendLoader) -> None:
    """Ask the backend of an abandoned job to stop it. Its errors do not matter."""
    if record.handle is not None:
        handle = JobHandle(backend=record.backend, handle_id=record.handle)
        with contextlib.suppress(Exception):  # SPEC-008 1.6: errors are ignored
            load(job.spec.backend, project_root=job.project.root).cancel(handle)


def _end_worker(job: store.Job, record: JobRecord, grace_seconds: float) -> None:
    """End the process tree of a worker that still holds its lock."""
    lock = job.directory / store.WORKER_LOCK_FILE
    # The held lock shows that the pid still names the worker.
    if record.worker_pid is not None and is_locked(lock):
        terminate_tree(
            record.worker_pid,
            is_running=lambda: is_locked(lock),
            grace_seconds=grace_seconds,
        )


def is_stale(beat: datetime | None, started: datetime, at: datetime) -> bool:
    """The lost rule of SPEC-008: the heartbeat is stale, or was never written long after the
    start."""
    if beat is None:
        return at - started > _START_GRACE
    return at - beat > _STALE_AFTER


def _is_lost(job: store.Job, record: JobRecord, at: datetime) -> bool:
    return is_stale(store.heartbeat_time(job), datetime.fromisoformat(record.created_at), at)


def refresh(
    project: Project,
    job_id: str,
    *,
    load: BackendLoader = load_backend,
    now: Callable[[], datetime] = store.now,
) -> JobRecord:
    """The job as its events say. A job whose worker stopped reporting fails as `worker_lost`."""
    job = store.load_job(project, job_id)
    record = _current(job)
    if record.state in TERMINAL_JOB_STATES or not _is_lost(job, record, now()):
        return record
    lost = store.move(job, JobState.FAILED, reason="worker_lost", lost=True)
    record = _current(job)
    if lost:
        _end_worker(job, record, _CANCEL_GRACE_SECONDS)  # a hung worker keeps the training lock
        _backend_cancel(job, record, load)
    return record


def _failure(code: ErrorCode, message: str, record: JobRecord) -> OpFailure:
    error = SubledgerError(code, message)
    item = ErrorItem(code=error.code, message=error.message, hint=error.hint)
    return OpFailure([item], data=record, run_id=record.run_id, job_id=record.job_id)


def wait_job(
    project: Project, job_id: str, *, timeout_s: int | None, poll_interval_ms: int = 500
) -> JobRecord:
    """Wait for the job to end and return it when it succeeded.

    Every other outcome raises `OpFailure` with the record as data. A timeout leaves the job
    running.
    """
    deadline = None if timeout_s is None else time.monotonic() + timeout_s
    while (record := refresh(project, job_id)).state not in TERMINAL_JOB_STATES:
        if deadline is not None and time.monotonic() >= deadline:
            raise _failure(ErrorCode.E_JOB_TIMEOUT, "The job has not ended yet.", record)
        time.sleep(poll_interval_ms / 1000)
    if record.state is JobState.SUCCEEDED:
        return record
    if record.state is JobState.CANCELLED:
        raise _failure(ErrorCode.E_JOB_CANCELLED, "The job was cancelled.", record)
    if record.reason == "budget_cap_hit":
        raise _failure(ErrorCode.E_BUDGET_EXCEEDED, "The job reached its budget cap.", record)
    raise _failure(ErrorCode.E_JOB_FAILED, "The job failed.", record)


def cancel_job(
    project: Project, job_id: str, *, grace_seconds: float = _CANCEL_GRACE_SECONDS
) -> OpResult[JobRecord]:
    """Ask the worker to stop. After the grace period, end its process tree and the job."""
    record = refresh(project, job_id)
    if record.state in TERMINAL_JOB_STATES:
        warning = WarningItem(code="already_terminal", message="The job has ended already.")
        return OpResult[JobRecord](
            data=record, warnings=[warning], run_id=record.run_id, job_id=job_id
        )
    job = store.load_job(project, job_id)
    (job.directory / store.CANCEL_FILE).touch()
    deadline = time.monotonic() + grace_seconds
    while record.state not in TERMINAL_JOB_STATES and time.monotonic() < deadline:
        time.sleep(_CANCEL_POLL_SECONDS)
        record = refresh(project, job_id)
    if record.state not in TERMINAL_JOB_STATES:
        _end_worker(job, record, grace_seconds)
        _backend_cancel(job, record, load_backend)
        store.move(job, JobState.CANCELLED)
        record = _current(job)
    return OpResult[JobRecord](data=record, run_id=record.run_id, job_id=job_id)


def list_jobs(project: Project, run_id: str | None = None) -> list[JobRecord]:
    """Every submitted job, or those of one run, oldest first."""
    records: list[JobRecord] = []
    for job_id in store.job_ids(project):
        try:
            record = refresh(project, job_id)
        except SubledgerError as err:
            if err.code is not ErrorCode.E_JOB_NOT_FOUND:
                raise
            continue  # another process is still writing this job
        if run_id is None or record.run_id == run_id:
            records.append(record)
    return sorted(records, key=lambda record: (record.created_at, record.job_id))


def follow_events(
    project: Project, job_id: str, since_seq: int = 0, poll_interval_ms: int = 1000
) -> Generator[Event]:
    """Yield the events of the job after `since_seq` until its terminal `StateEvent`."""
    job = store.load_job(project, job_id)
    seen = since_seq
    while True:
        # Refreshed before the read, so an ended job has its last event in the file.
        ended = refresh(project, job_id).state in TERMINAL_JOB_STATES
        for event in read_events(job.events_path, seen):
            seen = event.seq
            if event.job_id == job_id:
                yield event
                if isinstance(event, StateEvent) and event.state in TERMINAL_JOB_STATES:
                    return
        if ended:
            return
        time.sleep(poll_interval_ms / 1000)
