"""The event stream of a run: `events.jsonl`, the source of truth for job state (SPEC-008 1.5).

A writer passes an `EventDraft`; `EventWriter` adds `seq` and `ts` under an exclusive file lock.
A line a writer did not finish is ignored by readers and dropped by the next append.

A run can log thousands of lines, so a writer reads only the end of the file. `read_events`
checks every line.
"""

import contextlib
import os
from collections.abc import Callable, Generator, Sequence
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
_BLOCK_BYTES: Final = 8192
# In every state event line, as `canonical_json` writes it. Inside a string the quotes are escaped.
_STATE_MARK: Final = b'"type":"state"'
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


def _corrupt() -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, "events.jsonl holds a corrupt line.")


def _parse(data: bytes) -> list[Event]:
    """Return the events. A last line that is torn (no newline) or not valid is left out."""
    lines = data.split(b"\n")[:-1]  # what follows the last newline was never finished
    events: list[Event] = []
    for number, line in enumerate(lines, start=1):
        try:
            events.append(_EVENT.validate_json(line))
        except ValidationError as err:
            if number == len(lines):
                break
            raise _corrupt() from err
    return events


def _lines_from_end(path: Path) -> Generator[tuple[bytes, int]]:
    """Yield the finished lines, last first, each with the length of the file up to its end."""
    if not path.is_file():
        return
    with path.open("rb") as handle:
        position = end = handle.seek(0, os.SEEK_END)
        head, finished = b"", False
        while position > 0:
            step = min(_BLOCK_BYTES, position)
            position -= step
            handle.seek(position)
            head, *lines = (handle.read(step) + head).split(b"\n")
            if lines and not finished:
                end -= len(lines.pop())  # what follows the last newline was never finished
                finished = True
            for line in reversed(lines):
                yield line, end
                end -= len(line) + 1
        if finished:
            yield head, end


def _tail(path: Path) -> tuple[int, int]:
    """Return the `seq` of the last event and the length of the file up to the end of its line."""
    with contextlib.closing(_lines_from_end(path)) as lines:
        for number, (line, end) in enumerate(lines):
            try:
                return _EVENT.validate_json(line).seq, end
            except ValidationError as err:
                if number:  # only the last line can be one that a writer did not finish
                    raise _corrupt() from err
    return 0, 0


def read_events(events_path: Path, since_seq: int = 0) -> list[Event]:
    """Return the events with a `seq` above `since_seq`, ignoring one trailing partial line."""
    data = events_path.read_bytes() if events_path.is_file() else b""
    return [event for event in _parse(data) if event.seq > since_seq]


class EventLog:
    """The events of a run while its lock is held: read and append as one step."""

    def __init__(self, path: Path, clock: Callable[[], datetime]) -> None:
        self._path = path
        self._clock = clock
        self._seq, self._good = _tail(path)

    def last_state(self, job_id: str) -> StateEvent | None:
        """Return the last `StateEvent` of the job, looking from the end of the file."""
        with contextlib.closing(_lines_from_end(self._path)) as lines:
            for line, end in lines:
                if end > self._good or _STATE_MARK not in line:
                    continue
                try:
                    event = _EVENT.validate_json(line)
                except ValidationError as err:
                    raise _corrupt() from err
                if isinstance(event, StateEvent) and event.job_id == job_id:
                    return event
        return None

    def extend(self, drafts: Sequence[EventDraft]) -> list[Event]:
        """Number the drafts from the last `seq` and write their lines in one append."""
        events: list[Event] = []
        lines: list[bytes] = []
        ts = utc_now_iso(self._clock)
        for seq, draft in enumerate(drafts, start=self._seq + 1):
            line = canonical_json({**draft.model_dump(mode="json"), "seq": seq, "ts": ts})
            events.append(_EVENT.validate_json(line))
            lines.append(line + b"\n")
        data = b"".join(lines)
        with self._path.open("ab") as handle:
            handle.truncate(self._good)  # drops a line that another writer did not finish
            handle.write(data)
            handle.flush()
        self._seq += len(events)
        self._good += len(data)
        return events

    def append(self, draft: EventDraft) -> Event:
        return self.extend([draft])[0]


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

    def extend(self, drafts: Sequence[EventDraft]) -> list[Event]:
        """`append` for several events, under one lock and in one write."""
        with self.locked() as log:
            return log.extend(drafts)
