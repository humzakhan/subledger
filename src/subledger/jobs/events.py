"""The event stream of a run: `events.jsonl`, the source of truth for job state (SPEC-008 1.5).

A writer passes an `EventDraft`; `EventWriter` adds `seq` and `ts` under an exclusive file lock.
A line a writer did not finish is ignored by readers and dropped by the next append.
"""

import contextlib
from collections.abc import Callable, Generator
from datetime import datetime
from pathlib import Path
from typing import Annotated, Final, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    StringConstraints,
    TypeAdapter,
    ValidationError,
)

from subledger.backends.proc import hold_lock
from subledger.core import ErrorCode, SubledgerError, canonical_json, utc_now_iso
from subledger.jobs.models import JobState

__all__ = [
    "CostDraft",
    "CostEvent",
    "Event",
    "EventDraft",
    "EventLog",
    "EventWriter",
    "LogDraft",
    "LogEvent",
    "MetricDraft",
    "MetricEvent",
    "ProgressDraft",
    "ProgressEvent",
    "StateDraft",
    "StateEvent",
    "read_events",
]

_LOCK_WAIT_SECONDS: Final = 30.0
# Milliseconds are required, unlike the general `UtcTimestamp`.
_EventTime = Annotated[
    str, StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")
]


class EventDraft(BaseModel):
    """What the writer of an event knows. `EventWriter` adds `seq` and `ts`."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    run_id: str
    job_id: str | None


class ProgressDraft(EventDraft):
    type: Literal["progress"] = "progress"
    done: StrictInt
    total: StrictInt | None
    unit: str


class MetricDraft(EventDraft):
    type: Literal["metric"] = "metric"
    name: str
    step: StrictInt | None
    value: float = Field(allow_inf_nan=False)  # a training metric such as loss, never money


class CostDraft(EventDraft):
    type: Literal["cost"] = "cost"
    reserved_micro_usd: StrictInt
    spent_micro_usd: StrictInt
    cap_micro_usd: StrictInt


class LogDraft(EventDraft):
    type: Literal["log"] = "log"
    level: Literal["debug", "info", "warning", "error"]
    message: str
    source: Literal["core", "backend"]


class StateDraft(EventDraft):
    type: Literal["state"] = "state"
    state: JobState
    previous: JobState | None
    reason: str | None


class _Stamp(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    seq: StrictInt = Field(ge=1)  # per run, no gaps
    ts: _EventTime


class ProgressEvent(_Stamp, ProgressDraft):
    pass


class MetricEvent(_Stamp, MetricDraft):
    pass


class CostEvent(_Stamp, CostDraft):
    pass


class LogEvent(_Stamp, LogDraft):
    pass


class StateEvent(_Stamp, StateDraft):
    pass


Event = Annotated[
    ProgressEvent | MetricEvent | CostEvent | LogEvent | StateEvent, Field(discriminator="type")
]
_EVENT: Final[TypeAdapter[Event]] = TypeAdapter(Event)


def _parse(data: bytes) -> tuple[list[Event], int]:
    """Return the events and the length of the good part of the file.

    A last line that is torn (no newline) or not valid is left out of both.
    """
    lines = data.split(b"\n")[:-1]  # what follows the last newline was never finished
    events: list[Event] = []
    good = 0
    for number, line in enumerate(lines, start=1):
        try:
            events.append(_EVENT.validate_json(line))
        except ValidationError as err:
            if number == len(lines):
                break
            raise SubledgerError(
                ErrorCode.E_VALIDATION, "events.jsonl holds a corrupt line."
            ) from err
        good += len(line) + 1
    return events, good


def read_events(events_path: Path, since_seq: int = 0) -> list[Event]:
    """Return the events with a `seq` above `since_seq`, ignoring one trailing partial line."""
    data = events_path.read_bytes() if events_path.is_file() else b""
    return [event for event in _parse(data)[0] if event.seq > since_seq]


class EventLog:
    """The events of a run while its lock is held: read and append as one step."""

    def __init__(self, path: Path, clock: Callable[[], datetime]) -> None:
        self._path = path
        self._clock = clock
        data = path.read_bytes() if path.is_file() else b""
        self.events, self._good = _parse(data)

    def append(self, draft: EventDraft) -> Event:
        document = {
            **draft.model_dump(mode="json"),
            "seq": self.events[-1].seq + 1 if self.events else 1,
            "ts": utc_now_iso(self._clock),
        }
        event = _EVENT.validate_json(canonical_json(document))
        line = canonical_json(document) + b"\n"
        with self._path.open("ab") as handle:
            handle.truncate(self._good)  # drops a line that another writer did not finish
            handle.write(line)
            handle.flush()
        self._good += len(line)
        self.events.append(event)
        return event


class EventWriter:
    def __init__(self, events_path: Path, clock: Callable[[], datetime]) -> None:
        self._path = events_path
        self._clock = clock

    @contextlib.contextmanager
    def locked(self) -> Generator[EventLog]:
        """Hold the run's lock. `E_PROJECT_LOCKED` when another process keeps it."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with hold_lock(self._path.with_suffix(".lock"), wait_seconds=_LOCK_WAIT_SECONDS) as taken:
            if not taken:
                raise SubledgerError(
                    ErrorCode.E_PROJECT_LOCKED, "Another process holds the event lock of the run."
                )
            yield EventLog(self._path, self._clock)

    def append(self, draft: EventDraft) -> Event:
        """Assign `seq` = last + 1, write one line and flush."""
        with self.locked() as log:
            return log.append(draft)
