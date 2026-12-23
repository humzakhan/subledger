"""The job command handlers, called through `invoke` as every surface calls them."""

from subledger.api.registry import invoke
from subledger.core import Envelope, ErrorCode
from subledger.jobs.models import JobState
from subledger.taskspec.loader import load_task_file
from subledger.testing.fake_backend import FakeBackend
from subledger.testing.project import write_task
from tests.jobs.conftest import Bench, until


def _call(bench, operation: str, **request: str | int) -> Envelope:
    return invoke(operation, {"project": str(bench.root), **request})


def test_req_008_28_job_status_and_list_commands(bench) -> None:
    """REQ-008-28: `refresh` MUST take the job state from the last `StateEvent`; `job status` and
    `job list` answer with it."""
    done = bench.submit(bench.spec(bench.new_run()), FakeBackend())
    other = bench.queue()

    status = _call(bench, "job.status", job=done.job_id)
    assert status.ok, status.errors
    assert (status.job_id, status.run_id) == (done.job_id, done.run_id)
    assert status.data == done.model_dump(mode="json")

    listed = _call(bench, "job.list")
    assert listed.data == {"jobs": [done.model_dump(mode="json"), other.model_dump(mode="json")]}
    one = _call(bench, "job.list", run=other.run_id)
    assert one.data == {"jobs": [other.model_dump(mode="json")]}

    unknown = _call(bench, "job.status", job="job_0000000000000000")
    assert [error.code for error in unknown.errors] == [ErrorCode.E_JOB_NOT_FOUND]


def test_req_008_19_job_wait_command(bench) -> None:
    """REQ-008-19: `wait_job` MUST map `succeeded` to `ok`, `failed` to `E_JOB_FAILED` and a
    passed `timeout_s` to `E_JOB_TIMEOUT`."""
    done = bench.submit(bench.spec(bench.new_run()), FakeBackend())
    failed = bench.submit(bench.spec(bench.new_run()), FakeBackend(fail_at=1))
    waiting = bench.queue()

    assert _call(bench, "job.wait", job=done.job_id).ok
    lost = _call(bench, "job.wait", job=failed.job_id)
    assert [error.code for error in lost.errors] == [ErrorCode.E_JOB_FAILED]
    assert lost.data == failed.model_dump(mode="json")
    late = _call(bench, "job.wait", job=waiting.job_id, timeout_s=0)
    assert [error.code for error in late.errors] == [ErrorCode.E_JOB_TIMEOUT]
    negative = _call(bench, "job.wait", job=done.job_id, timeout_s=-1)
    assert [error.code for error in negative.errors] == [ErrorCode.E_VALIDATION]


def test_req_008_20_job_cancel_command(bench) -> None:
    """REQ-008-20: `cancel_job` MUST be idempotent, and cancelling a terminal job MUST return ok
    with an `already_terminal` warning."""
    backend = FakeBackend(finish_after_polls=10**9)
    record = bench.queue(backend)
    worker = bench.work_in_thread(record.job_id, backend)
    until(lambda: JobState.RUNNING in bench.states(record))

    first = _call(bench, "job.cancel", job=record.job_id)
    worker.join(timeout=60)
    again = _call(bench, "job.cancel", job=record.job_id)

    assert first.ok, first.errors
    assert first.warnings == []
    assert again.data == first.data
    assert [warning.code for warning in again.warnings] == ["already_terminal"]
    assert bench.states(record)[-1] is JobState.CANCELLED


def test_req_013_31_job_events_withholds_backend_log_text(bench) -> None:
    """REQ-013-31: For a `local_only` task, MCP results MUST contain no row text. Backend log
    text may quote a row (REQ-013-30, SPEC-008 RISK-04), so `job events` withholds it for every
    privacy class; the run directory keeps it."""
    sentinel = "zqrowsentinel"

    class Talkative(FakeBackend):
        def logs(self, handle, offset=0):
            chunk = super().logs(handle, offset)
            lines = [f"{line} {sentinel}" for line in chunk.lines]
            return chunk.model_copy(update={"lines": lines})

    for privacy_class in ("local_only", "public"):
        task = write_task(bench.project, "classify-logged", privacy_class=privacy_class)
        logged_bench = Bench(bench.project, load_task_file(task), bench.submitted)
        record = logged_bench.submit(logged_bench.spec(logged_bench.new_run()), Talkative())
        stored = logged_bench.events(record)
        logged = [event.seq for event in stored if sentinel in getattr(event, "message", "")]
        assert logged

        envelope = _call(logged_bench, "job.events", job=record.job_id)
        assert envelope.ok, envelope.errors
        assert sentinel not in envelope.model_dump_json()
        assert isinstance(envelope.data, dict)
        shown = {event["seq"]: event for event in envelope.data["events"]}
        assert list(shown) == [event.seq for event in stored]
        assert [shown[seq]["message"] for seq in logged] == ["withheld"] * len(logged)

        after_last = _call(logged_bench, "job.events", job=record.job_id, since=stored[-1].seq)
        assert after_last.data == {"events": []}
