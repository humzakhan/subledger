"""Job states, records and the submit request (SPEC-008 sections 1.1, 1.2 and 1.6)."""

from enum import StrEnum
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from subledger.backends.base import JobSpec
from subledger.core import ErrorCode, SubledgerError, UtcTimestamp

__all__ = [
    "TERMINAL_JOB_STATES",
    "JobData",
    "JobRecord",
    "JobState",
    "SubmitPlan",
    "SubmitRequest",
    "check_transition",
]


class JobState(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    CANCELLING = "cancelling"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


TERMINAL_JOB_STATES: Final = frozenset({JobState.SUCCEEDED, JobState.FAILED, JobState.CANCELLED})

_TRANSITIONS: Final[dict[JobState, frozenset[JobState]]] = {
    JobState.QUEUED: frozenset({JobState.RUNNING, JobState.CANCELLING, JobState.FAILED}),
    JobState.RUNNING: frozenset({JobState.SUCCEEDED, JobState.FAILED, JobState.CANCELLING}),
    JobState.CANCELLING: frozenset({JobState.CANCELLED, JobState.SUCCEEDED, JobState.FAILED}),
    JobState.SUCCEEDED: frozenset(),
    JobState.FAILED: frozenset(),
    JobState.CANCELLED: frozenset(),
}


def check_transition(source: JobState, target: JobState) -> None:
    """Raise `E_INTERNAL` unless section 1.1 allows `source` to `target`."""
    if target not in _TRANSITIONS[source]:
        raise SubledgerError(
            ErrorCode.E_INTERNAL, f"A job cannot go from {source.value} to {target.value}."
        )


class _Frozen(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class JobData(_Frozen):
    """The content of `state.json`: a `JobRecord` without its state."""

    job_id: str
    run_id: str
    task: str
    backend: str
    reason: str | None = None  # "worker_lost", an exception class, a backend code
    handle: str | None = None  # the backend handle id, once `submit` has returned
    worker_pid: int | None = None
    quote_micro_usd: StrictInt = Field(ge=0)
    reserved_micro_usd: StrictInt = Field(ge=0)
    cap_micro_usd: StrictInt = Field(ge=0)
    unreconciled: bool = False
    artifacts_fetched: bool = False
    last_log_offset: int = 0
    last_progress: tuple[int, int | None] | None = None
    last_cost_micro_usd: StrictInt = 0
    created_at: UtcTimestamp
    updated_at: UtcTimestamp


class JobRecord(JobData):
    state: JobState  # from the last `StateEvent`


class SubmitRequest(_Frozen):
    run_id: str
    job_spec: JobSpec


class SubmitPlan(_Frozen):
    """What a dry run of `submit_job` returns."""

    backend: str
    quote_micro_usd: StrictInt
    reserve_micro_usd: StrictInt
    allowed_micro_usd: StrictInt
    privacy: Literal["allowed"]
