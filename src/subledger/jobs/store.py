"""The files of one job and the one way to change its state (SPEC-008 section 1.2).

`.subledger/jobs/<job_id>/` holds `jobspec.json`, `state.json`, `heartbeat.json`, the `cancel`
marker, `worker.lock` and `worker.log`. The state itself is the last `StateEvent` in
`runs/<run_id>/events.jsonl`. `state.json` and the `jobs` row of `project.sqlite` are caches.
Every change of state or of `state.json` is made under the run's event lock.

Windows refuses to open or to replace a file that another process is using for an instant, so
reads and writes retry.
"""

import contextlib
import json
import re
import sqlite3
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

from pydantic import BaseModel, ConfigDict, ValidationError

from subledger.backends.base import JobSpec
from subledger.core import (
    ErrorCode,
    JsonValue,
    SubledgerError,
    UtcTimestamp,
    atomic_write_bytes,
    canonical_json,
    utc_now_iso,
)
from subledger.jobs.events import (
    Event,
    EventLog,
    EventWriter,
    StateDraft,
    StateEvent,
    read_events,
)
from subledger.jobs.models import (
    TERMINAL_JOB_STATES,
    JobData,
    JobRecord,
    JobState,
    check_transition,
)
from subledger.storage.project import Project

__all__ = [
    "CANCEL_FILE",
    "JOB_SPEC_FILE",
    "STATE_FILE",
    "WORKER_LOCK_FILE",
    "WORKER_LOG_FILE",
    "Job",
    "heartbeat_time",
    "job_events",
    "job_ids",
    "load_job",
    "move",
    "now",
    "read_beat",
    "read_record",
    "sync_index",
    "update",
    "write_beat",
    "write_file",
    "write_heartbeat",
]

JOB_SPEC_FILE: Final = "jobspec.json"
CANCEL_FILE: Final = "cancel"
WORKER_LOCK_FILE: Final = "worker.lock"
WORKER_LOG_FILE: Final = "worker.log"
STATE_FILE: Final = "state.json"
_HEARTBEAT_FILE: Final = "heartbeat.json"
_COST_FILE: Final = "cost.json"
_JOB_ID: Final = re.compile(r"job_[0-9a-f]{16}")
_RETRY_SECONDS: Final = 5.0
_INDEX_DDL: Final = (
    "CREATE TABLE IF NOT EXISTS jobs(job_id TEXT PRIMARY KEY, "
    "run_id TEXT NOT NULL REFERENCES runs(run_id), backend TEXT NOT NULL, "
    "state TEXT NOT NULL, updated_at TEXT NOT NULL)"
)
_INDEX_UPSERT: Final = (
    "INSERT INTO jobs VALUES (?, ?, ?, ?, ?) ON CONFLICT(job_id) DO UPDATE SET "
    "run_id = excluded.run_id, backend = excluded.backend, state = excluded.state, "
    "updated_at = excluded.updated_at WHERE (run_id, backend, state, updated_at) IS NOT "
    "(excluded.run_id, excluded.backend, excluded.state, excluded.updated_at)"
)


class _Heartbeat(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    pid: int
    ts: UtcTimestamp


def now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, slots=True)
class Job:
    """Where one job lives, and the spec it was submitted with."""

    project: Project
    job_id: str
    spec: JobSpec

    @property
    def directory(self) -> Path:
        return self.project.paths().job_dir(self.job_id)

    @property
    def run_dir(self) -> Path:
        return self.project.paths().run_dir(self.spec.run_id)

    @property
    def events_path(self) -> Path:
        return self.run_dir / "events.jsonl"

    def writer(self) -> EventWriter:
        return EventWriter(self.events_path, now)


def _retry[T](action: Callable[[], T]) -> T:
    deadline = time.monotonic() + _RETRY_SECONDS
    while True:
        try:
            return action()
        except PermissionError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.01)


def write_file(path: Path, document: JsonValue) -> None:
    """Replace `path` atomically with `document` as canonical JSON."""
    data = canonical_json(document)
    _retry(lambda: atomic_write_bytes(path, data))


def load_job(project: Project, job_id: str) -> Job:
    """`E_JOB_NOT_FOUND` for an id that names no job of the project."""
    # The pattern keeps a made-up id from naming a path.
    if _JOB_ID.fullmatch(job_id) is not None:
        path = project.paths().job_dir(job_id) / JOB_SPEC_FILE
        if path.is_file():
            return Job(project, job_id, JobSpec.model_validate_json(_retry(path.read_bytes)))
    raise SubledgerError(ErrorCode.E_JOB_NOT_FOUND, "No job has this id.")


def job_ids(project: Project) -> list[str]:
    """Return the ids of the jobs that have a spec, sorted."""
    directory = project.root / ".subledger" / "jobs"
    return sorted(path.parent.name for path in directory.glob(f"*/{JOB_SPEC_FILE}"))


def job_events(project: Project, job_id: str, since_seq: int = 0) -> list[Event]:
    """Return the events of the job with a `seq` above `since_seq`."""
    path = load_job(project, job_id).events_path
    return [event for event in read_events(path, since_seq) if event.job_id == job_id]


def _read_data(job: Job) -> JobData:
    path = job.directory / STATE_FILE
    return JobData.model_validate_json(_retry(path.read_bytes))


def _write_data(job: Job, data: JobData) -> None:
    write_file(job.directory / STATE_FILE, data.model_dump(mode="json"))


def read_record(job: Job, log: EventLog) -> JobRecord:
    """The job as its events say, and `state.json` brought in step with them."""
    event = log.last_state(job.job_id)
    if event is None:
        raise SubledgerError(ErrorCode.E_JOB_NOT_FOUND, "No job has this id.")
    stored = _read_data(job)
    data = stored.model_copy(update={"reason": event.reason})
    if event.ts > data.updated_at:
        data = data.model_copy(update={"updated_at": event.ts})
    if data != stored:
        _write_data(job, data)
    return JobRecord(**data.model_dump(), state=event.state)


def update(job: Job, **changes: str | int | bool | tuple[int, int | None] | None) -> None:
    """Change fields of `state.json`."""
    with job.writer().locked():
        data = _read_data(job)
        document = {**data.model_dump(), **changes, "updated_at": utc_now_iso(now)}
        _write_data(job, JobData.model_validate(document))


def _write_cost(job: Job, ending: JobState) -> None:
    """`cost.json` of the run (section 1.6). There is no ledger, so the last cost is actual."""
    rows: list[JsonValue] = []
    total = 0
    events = read_events(job.events_path)
    states = {event.job_id: event.state for event in events if isinstance(event, StateEvent)}
    for job_id in sorted({event.job_id for event in events if event.job_id}):
        other = load_job(job.project, job_id)
        data = _read_data(other)
        state = ending if job_id == job.job_id else states.get(job_id, ending)
        actual, quote = data.last_cost_micro_usd, data.quote_micro_usd
        total += actual
        rows.append(
            {
                "job_id": job_id,
                "backend": data.backend,
                "state": state.value,
                "quote_micro_usd": quote,
                "reserved_micro_usd": data.reserved_micro_usd,
                "actual_micro_usd": actual,
                "quote_error_bp": ((actual - quote) * 10000) // quote if quote > 0 else None,
                "unreconciled": data.unreconciled,
            }
        )
    write_file(
        job.run_dir / _COST_FILE,
        {"run_id": job.spec.run_id, "jobs": rows, "total_actual_micro_usd": total},
    )


def _steps(current: JobState, target: JobState) -> list[JobState]:
    """The transitions that lead from `current` to `target`, through the states between them."""
    if current is JobState.QUEUED and target is JobState.SUCCEEDED:
        return [JobState.RUNNING, target]
    if current in (JobState.QUEUED, JobState.RUNNING) and target is JobState.CANCELLED:
        return [JobState.CANCELLING, target]
    return [target]


def move(job: Job, target: JobState, *, reason: str | None = None, lost: bool = False) -> bool:
    """Take the job to `target`, one `StateEvent` per transition.

    Return False, and write nothing, when the job has ended already: another process got there
    first. `lost` marks a job whose cost nobody reported. A terminal state is written last, after
    `state.json` and `cost.json`, so a reader that sees it sees the final record.
    """
    with job.writer().locked() as log:
        last = log.last_state(job.job_id)
        current = None if last is None else last.state
        if current in TERMINAL_JOB_STATES:
            return False
        if current is target:
            return True
        for step in [target] if current is None else _steps(current, target):
            if current is not None:
                check_transition(current, step)
            note = reason if step is target else None
            data = _read_data(job)
            changes: dict[str, str | bool | None] = {"reason": note, "updated_at": utc_now_iso(now)}
            if lost:
                changes["unreconciled"] = True
            _write_data(job, data.model_copy(update=changes))
            if step in TERMINAL_JOB_STATES:
                _write_cost(job, step)
            log.append(
                StateDraft(
                    run_id=job.spec.run_id,
                    job_id=job.job_id,
                    state=step,
                    previous=current,
                    reason=note,
                )
            )
            current = step
    return True


def write_beat(directory: Path, pid: int) -> None:
    """`heartbeat.json` of the detached process that works in `directory`."""
    write_file(directory / _HEARTBEAT_FILE, {"pid": pid, "ts": utc_now_iso(now)})


def read_beat(directory: Path) -> tuple[int, datetime] | None:
    """The pid and the time of the last report, or None when there is no readable heartbeat."""
    path = directory / _HEARTBEAT_FILE
    with contextlib.suppress(FileNotFoundError, ValidationError, json.JSONDecodeError):
        beat = _Heartbeat.model_validate_json(_retry(path.read_bytes))
        return beat.pid, datetime.fromisoformat(beat.ts)
    return None


def write_heartbeat(job: Job, pid: int) -> None:
    write_beat(job.directory, pid)


def heartbeat_time(job: Job) -> datetime | None:
    """Return when the worker last reported, or None when there is no readable heartbeat."""
    beat = read_beat(job.directory)
    return None if beat is None else beat[1]


def sync_index(record: JobRecord, project: Project) -> None:
    """Make the `jobs` row of `project.sqlite` match the record. Workers never call this."""
    path = project.root / ".subledger" / "project.sqlite"
    values = (
        record.job_id,
        record.run_id,
        record.backend,
        record.state.value,
        record.updated_at,
    )
    with contextlib.closing(sqlite3.connect(path, timeout=30)) as con, con:
        con.execute(_INDEX_DDL)
        con.execute(_INDEX_UPSERT, values)
