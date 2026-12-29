"""`run_worker` and the lost-worker rule (SPEC-008 section 1.6)."""

import json
import os
import sys
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from subledger.backends.base import MANIFEST_FILE
from subledger.backends.predictions import DEV_PREDICTIONS_FILE
from subledger.backends.proc import is_locked, spawn_detached
from subledger.core import ErrorCode, SubledgerError, canonical_json, utc_now_iso
from subledger.jobs import runner, store
from subledger.jobs.events import CostEvent, ProgressEvent
from subledger.jobs.models import JobState
from subledger.jobs.service import refresh, wait_job
from subledger.testing.fake_backend import FakeBackend
from tests.jobs.conftest import HOLD_LOCK, until


class _Tampered(FakeBackend):
    """Changes the dev predictions after the manifest was written."""

    def fetch_artifacts(self, handle, dest):
        manifest = super().fetch_artifacts(handle, dest)
        (dest / DEV_PREDICTIONS_FILE).write_bytes(b"changed after the manifest")
        return manifest


class _Unlisted(FakeBackend):
    """Leaves the dev predictions out of the manifest."""

    def fetch_artifacts(self, handle, dest):
        manifest = super().fetch_artifacts(handle, dest)
        files = [entry for entry in manifest.files if entry.path != DEV_PREDICTIONS_FILE]
        manifest = manifest.model_copy(update={"files": files})
        (dest / MANIFEST_FILE).write_bytes(canonical_json(manifest.model_dump(mode="json")))
        return manifest


def test_req_008_18_no_duplicate_events(bench) -> None:
    """REQ-008-18: `run_worker` MUST write exactly one `StateEvent` per state transition and MUST
    NOT write a progress or cost event when the value has not changed since the previous one."""

    class Steady(FakeBackend):
        """Reports the same progress and cost twice before each change."""

        def status(self, handle):
            status = super().status(handle)
            step = status.progress[0] // 2
            return status.model_copy(update={"progress": (step, 3), "cost_micro_usd": 0})

    record = bench.submit(bench.spec(bench.new_run()), Steady(finish_after_polls=6))
    assert bench.states(record) == [JobState.QUEUED, JobState.RUNNING, JobState.SUCCEEDED]
    events = bench.events(record)
    done = [event.done for event in events if isinstance(event, ProgressEvent)]
    assert done == [0, 1, 2, 3]
    assert not [event for event in events if isinstance(event, CostEvent)]


def test_req_008_22_worker_lost_detected(bench, monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-008-22: `refresh` MUST fail a non-terminal job whose heartbeat is stale or missing,
    whatever the worker pid says, with reason `worker_lost`, settle its ledger at the reserved
    amount with `unreconciled` true, and write `cost.json`. Section 1.6: stale is older than
    `max(10 * poll_interval_ms, 30_000)` ms, missing counts only 120 s after submission, and the
    heartbeat is written on its own timer."""
    cancelled: list[str] = []

    class Spy(FakeBackend):
        def cancel(self, handle):
            cancelled.append(handle.handle_id)
            raise SubledgerError(ErrorCode.E_JOB_NOT_FOUND, "gone")  # errors are ignored

    def after(record, seconds: float) -> Callable[[], datetime]:
        """A clock that stands `seconds` after the job was submitted."""
        moment = datetime.fromisoformat(record.created_at) + timedelta(seconds=seconds)
        return lambda: moment

    def heartbeat(record) -> Path:
        return bench.project.paths().job_dir(record.job_id) / "heartbeat.json"

    def check_lost(record, seconds: float) -> None:
        lost = refresh(bench.project, record.job_id, now=after(record, seconds))
        assert (lost.state, lost.reason, lost.unreconciled) == (
            JobState.FAILED,
            "worker_lost",
            True,
        )
        cost = json.loads((bench.root / "runs" / record.run_id / "cost.json").read_bytes())
        assert cost == {
            "run_id": record.run_id,
            "jobs": [
                {
                    "job_id": record.job_id,
                    "backend": "fake",
                    "state": "failed",
                    "quote_micro_usd": 0,
                    "reserved_micro_usd": 0,
                    "actual_micro_usd": 0,
                    "quote_error_bp": None,
                    "unreconciled": True,
                }
            ],
            "total_actual_micro_usd": 0,
        }
        assert refresh(bench.project, record.job_id) == lost  # once

    def state_at(record, seconds: float) -> JobState:
        return refresh(bench.project, record.job_id, now=after(record, seconds)).state

    # No worker has reported yet: it has 120 s to start.
    missing = bench.queue()
    assert not heartbeat(missing).exists()
    assert state_at(missing, 119) is JobState.QUEUED
    check_lost(missing, 121)

    # A heartbeat goes stale after 30 s, however young the job is. Its pid is alive: this one.
    stale = bench.queue()
    beat = utc_now_iso(after(stale, 1))
    heartbeat(stale).write_text(json.dumps({"pid": os.getpid(), "ts": beat}), encoding="utf-8")
    assert state_at(stale, 30) is JobState.QUEUED
    check_lost(stale, 32)

    # The beat has its own timer, so a slow backend call does not stop it.
    monkeypatch.setattr(runner, "_HEARTBEAT_SECONDS", 0.01)

    class Slow(FakeBackend):
        def submit(self, job):
            # `heartbeat_time` retries: Windows refuses a read while the beat replaces the file.
            beating = store.load_job(bench.project, record.job_id)
            first = store.heartbeat_time(beating)
            until(lambda: store.heartbeat_time(beating) != first)
            return super().submit(job)

    # A hung worker still holds its lock, and the machine's training lock with it: it is ended.
    hung = bench.queue()
    lock = bench.project.paths().job_dir(hung.job_id) / "worker.lock"
    holder = spawn_detached(
        [sys.executable, "-c", HOLD_LOCK, str(lock)], log_path=bench.root / "holder.log"
    )
    store.update(store.load_job(bench.project, hung.job_id), worker_pid=holder.pid)
    until(lambda: is_locked(lock))
    assert state_at(hung, 121) is JobState.FAILED
    holder.wait(timeout=20)
    until(lambda: not is_locked(lock))  # Windows may free a dead process's lock a little late

    record = bench.queue()
    done = runner.run_worker(bench.project, record.job_id, Slow(), poll_interval_ms=1)
    assert done.state is JobState.SUCCEEDED

    # With a handle, the lost job's backend is asked to stop; its errors do not matter.
    class Holder(FakeBackend):
        def status(self, handle):
            raise KeyboardInterrupt  # the worker dies here, after `submit`

    record = bench.queue()
    with pytest.raises(KeyboardInterrupt):
        runner.run_worker(bench.project, record.job_id, Holder(), poll_interval_ms=1)
    heartbeat(record).unlink()
    refresh(bench.project, record.job_id, load=lambda *_a, **_k: Spy(), now=after(record, 121))
    assert len(cancelled) == 1


def test_req_008_25_submit_exception_releases_reservation(bench) -> None:
    """REQ-008-25: When `backend.submit` raises inside the worker, the job MUST end `failed` with
    the exception class in `reason`, the reservation MUST be released with no spend, and
    `wait_job` MUST return `E_JOB_FAILED`."""
    backend = FakeBackend(transient_error_on_submit=True)
    record = bench.submit(bench.spec(bench.new_run()), backend)
    assert record.state is JobState.FAILED
    assert record.reason == "SubledgerError:E_BACKEND_TRANSIENT"
    assert (record.reserved_micro_usd, record.last_cost_micro_usd) == (0, 0)
    cost = json.loads((bench.root / "runs" / record.run_id / "cost.json").read_bytes())
    assert cost["total_actual_micro_usd"] == 0
    with pytest.raises(Exception) as raised:  # noqa: PT011 - an OpFailure, checked below
        wait_job(bench.project, record.job_id, timeout_s=0)
    assert [item.code for item in raised.value.errors] == [ErrorCode.E_JOB_FAILED]


def test_req_008_27_artifacts_fetched_before_terminal_event(
    bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-008-27: On `succeeded`, `run_worker` MUST fetch and verify the artifacts and write
    `predictions.parquet` before it appends the terminal `StateEvent`, and a failed verification
    MUST end the job `failed` with reason `artifact_hash_mismatch`."""
    seen: list[list[JobState]] = []
    real = runner.atomic_write_bytes

    def spy(path: Path, data: bytes) -> None:
        if path.name == "predictions.parquet":
            text = (path.parent / "events.jsonl").read_text(encoding="utf-8")
            seen.append([json.loads(line).get("state") for line in text.splitlines()])
        real(path, data)

    monkeypatch.setattr(runner, "atomic_write_bytes", spy)
    record = bench.submit(bench.spec(bench.new_run()), FakeBackend())
    run_dir = bench.root / "runs" / record.run_id
    assert (record.state, record.artifacts_fetched) == (JobState.SUCCEEDED, True)
    fetched = run_dir / "artifacts" / "fake" / DEV_PREDICTIONS_FILE
    assert (run_dir / "predictions.parquet").read_bytes() == fetched.read_bytes()
    assert (run_dir / "artifacts" / "fake" / MANIFEST_FILE).is_file()
    assert len(seen) == 1
    assert "succeeded" not in seen[0]

    broken = bench.submit(bench.spec(bench.new_run()), _Tampered())
    assert (broken.state, broken.reason) == (JobState.FAILED, "artifact_hash_mismatch")
    assert not (bench.root / "runs" / broken.run_id / "predictions.parquet").exists()


def test_req_008_27_missing_dev_predictions_fail_the_job(bench) -> None:
    """REQ-008-27: `run_worker` MUST write `predictions.parquet` before it appends the terminal
    `StateEvent`; a manifest with no dev predictions cannot end the job `succeeded`."""
    record = bench.submit(bench.spec(bench.new_run()), _Unlisted())
    assert (record.state, record.reason) == (JobState.FAILED, "dev_predictions_missing")
    assert not record.artifacts_fetched
    assert not (bench.root / "runs" / record.run_id / "predictions.parquet").exists()
