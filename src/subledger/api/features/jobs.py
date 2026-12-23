"""Jobs: `job status`, `job wait`, `job events`, `job cancel` and `job list` (SPEC-013)."""

from collections.abc import Generator, Mapping, Sequence
from pathlib import Path
from typing import Final

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from subledger.api.context import open_project
from subledger.api.features.common import (
    Feature,
    Operation,
    argument,
    command,
    flag,
    operation,
    option,
    tool,
)
from subledger.api.models import CommandSpec
from subledger.backends.base import BackendProtocol, Capabilities, JobSpec
from subledger.backends.torch_common.weights import ModelSource
from subledger.core import OpResult
from subledger.core.envelope import Envelope
from subledger.core.errors import (
    DEFAULT_HINTS,
    ErrorCode,
    ErrorItem,
    OpFailure,
    SubledgerError,
)
from subledger.core.types import JsonValue
from subledger.jobs import service, store
from subledger.jobs.events import Event, LogEvent
from subledger.jobs.models import JobRecord, SubmitRequest
from subledger.jobs.runner import SubprocessRunner
from subledger.storage.project import Project
from subledger.taskspec.models import TaskSpec

__all__ = ["FEATURE", "EventList", "JobList", "follow_job_events", "require_weights", "run_job"]

_FOLLOW_POLL_MS: Final = 200
_RUN_TIMEOUT_S: Final = 6 * 3600  # one rung: a local fine-tune trains for hours
_RUN_POLL_MS: Final = 50


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    project: Path | None = None


class JobRequest(_Request):
    job: str


class JobWaitRequest(JobRequest):
    timeout_s: int | None = Field(default=None, ge=0)


class JobEventsRequest(JobRequest):
    since: int = Field(default=0, ge=0)
    follow: bool = False  # the command line only: it streams through `follow_job_events`


class JobListRequest(_Request):
    run: str | None = None


class EventList(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    events: list[Event]


class JobList(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    jobs: list[JobRecord]


def _record(record: JobRecord) -> OpResult[BaseModel]:
    return OpResult(data=record, run_id=record.run_id, job_id=record.job_id)


def _status(request: JobRequest) -> OpResult[BaseModel]:
    return _record(service.refresh(open_project(request.project), request.job))


def _wait(request: JobWaitRequest) -> OpResult[BaseModel]:
    project = open_project(request.project)
    return _record(service.wait_job(project, request.job, timeout_s=request.timeout_s))


def require_weights(model_ref: str | None, backend: Capabilities) -> None:
    """Refuse a model rung of a local backend whose weights are not in the model cache.

    The error is the one the backend's own `submit` raises, with its `model fetch` hint.
    """
    if model_ref is None or backend.data_leaves_machine:
        return
    source = ModelSource()
    entry = source.entry(model_ref)
    if entry.file_sha256:  # a classic model has no weights
        source.present(entry)


def _with_backend_code(failure: OpFailure) -> OpFailure:
    """The failure under the code the backend raised, when the job records one.

    A job keeps no message or hint of a backend (REQ-008-23), so both come from the code.
    """
    record = failure.data
    reason = record.reason if isinstance(record, JobRecord) else None
    name = (reason or "").partition(":")[2]
    if name not in ErrorCode:
        return failure
    code = ErrorCode(name)
    item = ErrorItem(code=code, message="The backend failed the job.", hint=DEFAULT_HINTS[code])
    return OpFailure([item], data=record, run_id=failure.run_id, job_id=failure.job_id)


def run_job(project: Project, job: JobSpec, spec: TaskSpec, backend: BackendProtocol) -> str:
    """Submit one training job and wait until it succeeds. Return its id.

    A job that outlives the wait is cancelled.
    """
    request = SubmitRequest(run_id=job.run_id, job_spec=job)
    job_id = service.submit_job(project, request, spec, backend, SubprocessRunner()).job_id
    if job_id is None:  # only a dry run has none
        raise SubledgerError(ErrorCode.E_INTERNAL, "The job was not submitted.")
    try:
        service.wait_job(project, job_id, timeout_s=_RUN_TIMEOUT_S, poll_interval_ms=_RUN_POLL_MS)
    except OpFailure as failure:
        if failure.errors[0].code == ErrorCode.E_JOB_TIMEOUT:
            service.cancel_job(project, job_id)
        raise _with_backend_code(failure) from failure
    return job_id


def _safe(event: Event) -> Event:
    """Backend log text may quote a row: withheld, whatever the class."""
    hidden = isinstance(event, LogEvent) and event.source == "backend"
    return event.model_copy(update={"message": "withheld"}) if hidden else event


def _envelope(data: dict[str, JsonValue], record: JobRecord) -> Envelope:
    return Envelope(
        ok=True,
        data=data,
        warnings=[],
        errors=[],
        run_id=record.run_id,
        job_id=record.job_id,
        cost_usd=None,
    )


def follow_job_events(values: Mapping[str, object]) -> Generator[Envelope]:
    """`job events --follow`: one envelope for each event as it is read, then one with `done`
    and the terminal state (REQ-013-23)."""
    try:
        request = JobEventsRequest.model_validate(values)
        project = open_project(request.project)
        record = service.refresh(project, request.job)
        events = service.follow_events(project, request.job, request.since, _FOLLOW_POLL_MS)
        for event in events:
            yield _envelope(_safe(event).model_dump(mode="json"), record)
        record = service.refresh(project, request.job)
        yield _envelope({"done": True, "state": record.state.value}, record)
    except (SubledgerError, ValidationError) as err:
        if isinstance(err, ValidationError):  # the value is not repeated: it may be row content
            err = SubledgerError(ErrorCode.E_VALIDATION, "A `job events` option is out of range.")
        yield Envelope(
            ok=False,
            data=None,
            warnings=[],
            errors=[err.to_item()],
            run_id=None,
            job_id=None,
            cost_usd=None,
        )


def _events(request: JobEventsRequest) -> OpResult[BaseModel]:
    """The events so far."""
    project = open_project(request.project)
    record = service.refresh(project, request.job)
    events = [_safe(event) for event in store.job_events(project, request.job, request.since)]
    return OpResult(data=EventList(events=events), run_id=record.run_id, job_id=record.job_id)


def _cancel(request: JobRequest) -> OpResult[BaseModel]:
    result = service.cancel_job(open_project(request.project), request.job)
    return OpResult(
        data=result.data, warnings=result.warnings, run_id=result.run_id, job_id=result.job_id
    )


def _list(request: JobListRequest) -> OpResult[BaseModel]:
    jobs = service.list_jobs(open_project(request.project), request.run)
    return OpResult(data=JobList(jobs=jobs), run_id=request.run)


def _operations(_commands: Sequence[CommandSpec]) -> tuple[tuple[str, Operation], ...]:
    return (
        operation("job.status", JobRequest, JobRecord, _status),
        operation("job.wait", JobWaitRequest, JobRecord, _wait),
        operation("job.events", JobEventsRequest, EventList, _events),
        operation("job.cancel", JobRequest, JobRecord, _cancel, mutating=True),
        operation("job.list", JobListRequest, JobList, _list),
    )


_JOB = argument("JOB", "str", "Job id (job_...).")

FEATURE = Feature(
    operations=_operations,
    commands=(
        command(
            "job status",
            "job.status",
            "Show the state of a job. A job whose worker stopped reporting is shown as failed.",
            "job-record",
            args=(_JOB,),
            errors=(7,),
        ),
        command(
            "job wait",
            "job.wait",
            "Wait until a job ends. Exit 7 means it failed, was cancelled or --timeout-s passed.",
            "job-record",
            args=(_JOB, option("--timeout-s", "int", "Stop waiting after this many seconds.")),
            errors=(5, 7),
        ),
        command(
            "job events",
            "job.events",
            "List the events of a job so far. Backend log text is withheld.",
            "event-list",
            args=(
                _JOB,
                option("--since", "int", "Only events after this seq."),
                flag("--follow", "Print one envelope for each event until the job ends."),
            ),
            errors=(7,),
        ),
        command(
            "job cancel",
            "job.cancel",
            "Stop a job. A job that has ended already is left as it is, with a warning.",
            "job-record",
            args=(_JOB,),
            mutating=True,
            errors=(7,),
        ),
        command(
            "job list",
            "job.list",
            "List the jobs of the project, oldest first.",
            "job-list",
            args=(option("--run", "str", "Only the jobs of this run."),),
            errors=(7,),
        ),
    ),
    tools=(
        tool(
            "job_status",
            "job.status",
            "job status",
            "{job, project?}",
            "job-record",
            "Show the state of a job.",
            milestone="M1",
        ),
        tool(
            "job_wait",
            "job.wait",
            "job wait",
            "{job, timeout_s?, project?}",
            "job-record",
            "Wait until a job ends or the timeout passes. A timeout leaves the job running.",
            milestone="M1",
        ),
        tool(
            "job_events",
            "job.events",
            "job events",
            "{job, since?, project?}",
            "event-list",
            "List the events of a job after a seq number.",
            milestone="M1",
        ),
        tool(
            "job_cancel",
            "job.cancel",
            "job cancel",
            "{job, project?}",
            "job-record",
            "Stop a job.",
            milestone="M1",
        ),
        tool(
            "job_list",
            "job.list",
            "job list",
            "{run?, project?}",
            "job-list",
            "List the jobs of the project.",
            milestone="M1",
        ),
    ),
)
