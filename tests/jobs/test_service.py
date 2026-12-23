"""Submit, wait, cancel and refresh (SPEC-008 section 1.6)."""

import json
import sqlite3
from contextlib import closing

import pytest

from subledger.backends.base import Capabilities
from subledger.core import ErrorCode, OpFailure, SubledgerError
from subledger.jobs import store
from subledger.jobs.models import JobState, SubmitRequest
from subledger.jobs.service import cancel_job, refresh, submit_job, wait_job
from subledger.testing.fake_backend import FakeBackend
from tests.jobs.conftest import NullRunner, until


def _submit(bench, spec, backend, *, dry_run: bool = False):
    request = SubmitRequest(run_id=spec.run_id, job_spec=spec)
    return submit_job(bench.project, request, bench.task, backend, NullRunner(), dry_run=dry_run)


def _files(bench) -> dict[str, bytes]:
    return {path.as_posix(): path.read_bytes() for path in bench.root.rglob("*") if path.is_file()}


def test_req_008_03_privacy_refusal_before_estimate(bench) -> None:
    """REQ-008-03: `submit_job` MUST raise `E_PRIVACY_REFUSED` before calling `backend.estimate`,
    and before any file or ledger write, when the task is `local_only` and the backend's
    `data_leaves_machine` is true or unknown, including in dry-run."""
    estimated: list[str] = []

    class Spy(FakeBackend):
        def __init__(self, leaves: bool | None) -> None:
            super().__init__()
            self.leaves = leaves

        def capabilities(self) -> Capabilities:
            fields = {**super().capabilities().model_dump(), "data_leaves_machine": self.leaves}
            return Capabilities.model_construct(**fields)

        def estimate(self, job):
            estimated.append(job.run_id)
            return super().estimate(job)

    spec = bench.spec(bench.new_run())
    before = _files(bench)
    for leaves in (True, None):
        for dry_run in (False, True):
            with pytest.raises(SubledgerError) as raised:
                _submit(bench, spec, Spy(leaves), dry_run=dry_run)
            assert raised.value.code is ErrorCode.E_PRIVACY_REFUSED
    assert estimated == []
    assert _files(bench) == before


def test_req_008_19_wait_result_mapping_and_timeout(bench) -> None:
    """REQ-008-19: `wait_job` MUST map `succeeded` to `ok`, `cancelled` to `E_JOB_CANCELLED`,
    `failed` with `reason == "budget_cap_hit"` to `E_BUDGET_EXCEEDED`, and every other `failed`
    to `E_JOB_FAILED`, and MUST return `E_JOB_TIMEOUT` when `timeout_s` elapses while leaving the
    job running."""

    def code(job_id: str, timeout_s: int = 0) -> ErrorCode:
        with pytest.raises(OpFailure) as raised:
            wait_job(bench.project, job_id, timeout_s=timeout_s, poll_interval_ms=1)
        assert raised.value.job_id == job_id
        return raised.value.errors[0].code

    done = bench.submit(bench.spec(bench.new_run()), FakeBackend())
    assert wait_job(bench.project, done.job_id, timeout_s=None).state is JobState.SUCCEEDED
    failed = bench.submit(bench.spec(bench.new_run()), FakeBackend(fail_at=1))
    assert code(failed.job_id) is ErrorCode.E_JOB_FAILED
    for reason, expected in (
        ("budget_cap_hit", ErrorCode.E_BUDGET_EXCEEDED),
        ("worker_lost", ErrorCode.E_JOB_FAILED),
    ):
        record = bench.queue()
        job = store.load_job(bench.project, record.job_id)
        store.move(job, JobState.FAILED, reason=reason)
        assert code(record.job_id) is expected
    record = bench.queue()
    store.move(store.load_job(bench.project, record.job_id), JobState.CANCELLED)
    assert code(record.job_id) is ErrorCode.E_JOB_CANCELLED
    waiting = bench.queue()
    assert code(waiting.job_id, timeout_s=1) is ErrorCode.E_JOB_TIMEOUT
    assert refresh(bench.project, waiting.job_id).state is JobState.QUEUED


def test_req_008_20_cancel_idempotent(bench) -> None:
    """REQ-008-20: `cancel_job` MUST be idempotent, MUST end a running fake job as `cancelled`
    through the worker, and cancelling a terminal job MUST return ok with an `already_terminal`
    warning and change nothing."""
    backend = FakeBackend(finish_after_polls=10**9)
    record = bench.queue(backend)
    worker = bench.work_in_thread(record.job_id, backend)
    until(lambda: JobState.RUNNING in bench.states(record))

    first = cancel_job(bench.project, record.job_id)
    worker.join(timeout=60)
    assert first.data is not None
    assert first.data.state is JobState.CANCELLED
    assert first.warnings == []
    assert bench.states(record) == [
        JobState.QUEUED,
        JobState.RUNNING,
        JobState.CANCELLING,
        JobState.CANCELLED,
    ]
    assert any(getattr(e, "message", "") == "cancelled" for e in bench.events(record))

    before = _files(bench)
    again = cancel_job(bench.project, record.job_id)
    assert again.data == first.data
    assert [warning.code for warning in again.warnings] == ["already_terminal"]
    assert _files(bench) == before


def test_req_008_28_state_from_events(bench) -> None:
    """REQ-008-28: `refresh` MUST take the job state from the last `StateEvent` and MUST rewrite
    `state.json` and the `jobs` index row when they disagree with it."""
    record = bench.submit(bench.spec(bench.new_run()), FakeBackend(fail_at=1))
    state_file = bench.project.paths().job_dir(record.job_id) / "state.json"
    database = bench.root / ".subledger" / "project.sqlite"

    def row() -> tuple[str, str]:
        with closing(sqlite3.connect(database)) as con:
            return con.execute("SELECT state, updated_at FROM jobs").fetchone()

    assert refresh(bench.project, record.job_id) == record
    assert row() == ("failed", record.updated_at)
    good = state_file.read_bytes()
    document = json.loads(good)
    assert "state" not in document
    state_file.write_text(json.dumps({**document, "reason": "stale"}), encoding="utf-8")
    with closing(sqlite3.connect(database)) as con, con:
        con.execute("UPDATE jobs SET state = 'running'")
    assert refresh(bench.project, record.job_id) == record
    assert json.loads(state_file.read_bytes()) == document
    assert row() == ("failed", record.updated_at)


def test_req_008_29_backend_not_ready(bench) -> None:
    """REQ-008-29: `submit_job` MUST return `E_BACKEND_UNAVAILABLE` with `not_ready_reason` as
    the hint, and start no worker, when `capabilities().ready` is false."""

    class NotReady(FakeBackend):
        def capabilities(self) -> Capabilities:
            update = {"ready": False, "not_ready_reason": "install the extra"}
            return super().capabilities().model_copy(update=update)

    spec = bench.spec(bench.new_run())
    before = _files(bench)
    with pytest.raises(SubledgerError) as raised:
        _submit(bench, spec, NotReady())  # NullRunner: a start would leave job files
    assert raised.value.code is ErrorCode.E_BACKEND_UNAVAILABLE
    assert raised.value.hint == "install the extra"
    assert _files(bench) == before
