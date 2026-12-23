"""The event stream (SPEC-008 section 1.5)."""

import json
import subprocess
import sys
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from pydantic import TypeAdapter, ValidationError

from subledger.core import ErrorCode, SubledgerError
from subledger.jobs.events import Event, EventWriter, LogDraft, StateEvent, read_events
from subledger.jobs.models import JobState
from subledger.jobs.service import follow_events
from subledger.testing.fake_backend import FakeBackend

_WRITE_50 = """
import sys
from datetime import UTC, datetime
from pathlib import Path
from subledger.jobs.events import EventWriter, LogDraft

writer = EventWriter(Path(sys.argv[1]), lambda: datetime.now(UTC))
for number in range(50):
    writer.append(LogDraft(run_id="run_a", job_id="job_a", level="info",
                           message=f"{sys.argv[2]}:{number}", source="core"))
"""


def _draft(message: str) -> LogDraft:
    return LogDraft(run_id="run_a", job_id="job_a", level="info", message=message, source="core")


def test_req_008_14_event_models() -> None:
    """REQ-008-14: The five event models MUST validate through the `Event` discriminated union,
    reject unknown fields, and use the `ts` format `YYYY-MM-DDTHH:MM:SS.mmmZ`."""
    adapter = TypeAdapter(Event)
    base: dict[str, Any] = {
        "seq": 1,
        "ts": "2026-01-02T03:04:05.006Z",
        "run_id": "run_a",
        "job_id": None,
    }
    bodies: list[dict[str, Any]] = [
        {"type": "progress", "done": 1, "total": None, "unit": "steps"},
        {"type": "metric", "name": "loss", "step": 2, "value": 0.5},
        {"type": "cost", "reserved_micro_usd": 0, "spent_micro_usd": 0, "cap_micro_usd": 0},
        {"type": "log", "level": "info", "message": "m", "source": "backend"},
        {"type": "state", "state": "running", "previous": "queued", "reason": None},
    ]
    for body in bodies:
        document = {**base, **body}
        event = adapter.validate_json(json.dumps(document))
        assert event.model_dump(mode="json") == document
        for bad in (
            {**document, "extra": 1},
            {**document, "ts": "2026-01-02T03:04:05Z"},
        ):
            with pytest.raises(ValidationError):
                adapter.validate_json(json.dumps(bad))
    cost = {**base, **bodies[2], "spent_micro_usd": 1.5}
    with pytest.raises(ValidationError):
        adapter.validate_json(json.dumps(cost))


def test_req_008_15_concurrent_writers_contiguous_seq(tmp_path: Path) -> None:
    """REQ-008-15: `EventWriter.append` MUST write one complete JSON line per event with `seq`
    equal to the previous `seq` plus one, and 4 concurrent writers appending 50 events each MUST
    produce `seq` 1 to 200 with no gap and no duplicate."""
    path = tmp_path / "events.jsonl"
    writers = [
        subprocess.Popen([sys.executable, "-c", _WRITE_50, str(path), str(n)]) for n in range(4)
    ]
    assert [writer.wait(timeout=120) for writer in writers] == [0, 0, 0, 0]
    lines = path.read_bytes().split(b"\n")
    assert lines[-1] == b""
    documents = [json.loads(line) for line in lines[:-1]]
    assert [document["seq"] for document in documents] == list(range(1, 201))
    assert len({document["message"] for document in documents}) == 200


def test_req_008_16_partial_line_and_since(tmp_path: Path) -> None:
    """REQ-008-16: `read_events` MUST ignore a final line that is not valid JSON, and
    `since_seq` MUST return only events with a higher `seq`."""
    path = tmp_path / "events.jsonl"
    writer = EventWriter(path, lambda: datetime.now(UTC))
    for message in ("a", "b", "c"):
        writer.append(_draft(message))
    whole = path.read_bytes()
    for tail in (b'{"seq": 4, "ty', b'{"seq": 4, "ty\n'):
        path.write_bytes(whole + tail)
        assert [event.seq for event in read_events(path)] == [1, 2, 3]
        assert [event.seq for event in read_events(path, since_seq=2)] == [3]
    # The next append drops the torn line, so the file stays readable.
    assert writer.append(_draft("d")).seq == 4
    assert [event.seq for event in read_events(path)] == [1, 2, 3, 4]
    # A batch is numbered in order, and a line longer than one read from the end is found whole.
    assert [event.seq for event in writer.extend([_draft("e"), _draft("x" * 20_000)])] == [5, 6]
    assert writer.append(_draft("f")).seq == 7
    assert [event.seq for event in read_events(path)] == [1, 2, 3, 4, 5, 6, 7]
    path.write_bytes(b"not json\n" + whole)
    with pytest.raises(SubledgerError) as raised:
        read_events(path)
    assert raised.value.code is ErrorCode.E_VALIDATION


def test_req_008_17_follow_stops_at_terminal(bench) -> None:
    """REQ-008-17: `follow_events` MUST yield every event once and MUST stop after the terminal
    `StateEvent` of the job."""
    backend = FakeBackend()
    record = bench.queue(backend)
    seen: list[Event] = []

    def follow() -> None:
        seen.extend(follow_events(bench.project, record.job_id, poll_interval_ms=1))

    follower = threading.Thread(target=follow, daemon=True)
    follower.start()
    bench.work_in_thread(record.job_id, backend).join(timeout=60)
    follower.join(timeout=60)
    assert not follower.is_alive()
    assert seen == bench.events(record)
    last = seen[-1]
    assert isinstance(last, StateEvent)
    assert last.state is JobState.SUCCEEDED
    # Resuming at or past the terminal event ends at once.
    assert list(follow_events(bench.project, record.job_id, since_seq=last.seq)) == []


def test_req_008_23_core_events_have_no_dataset_values(bench) -> None:
    """REQ-008-23: Events with `source = "core"` MUST NOT contain any value from the training
    dataset, as checked with sentinel strings in the rows."""
    sentinel = "zqrowsentinel"

    class Leaky(FakeBackend):
        def submit(self, job):
            raise ValueError(f"bad row {sentinel}")

    class LeakyStatus(FakeBackend):
        def __init__(self, message: str) -> None:
            super().__init__()
            self._message = message

        def status(self, handle):
            status = super().status(handle)
            return status.model_copy(update={"state": "failed", "message": self._message})

    # A row value can look like a code (`snake_case`) or like an exception class.
    messages = (f"row {sentinel}", f"acme_{sentinel}", f"{sentinel}Error")
    for backend in (Leaky(), *(LeakyStatus(message) for message in messages)):
        record = bench.submit(bench.spec(bench.new_run()), backend)
        assert record.state is JobState.FAILED
        assert sentinel not in str(record)
        core = [
            event for event in bench.events(record) if getattr(event, "source", "core") == "core"
        ]
        assert core
        assert sentinel not in "".join(event.model_dump_json() for event in core)
