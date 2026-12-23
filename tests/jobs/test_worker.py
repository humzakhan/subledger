"""`run_worker` and the lost-worker rule (SPEC-008 section 1.6)."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from subledger.backends.base import MANIFEST_FILE, ArtifactFile
from subledger.backends.predictions import DEV_PREDICTIONS_FILE
from subledger.core import ErrorCode, SubledgerError, canonical_json, sha256_file, utc_now_iso
from subledger.jobs import runner
from subledger.jobs.events import CostEvent, ProgressEvent
from subledger.jobs.models import JobState
from subledger.jobs.service import refresh, wait_job
from subledger.testing.fake_backend import FakeBackend

_PREDICTIONS = b"synthetic predictions"


class _WithPredictions(FakeBackend):
    """A fake whose artifacts also hold a dev predictions file."""

    def __init__(self, *, tamper: bool = False) -> None:
        super().__init__(finish_after_polls=1)
        self._tamper = tamper

    def fetch_artifacts(self, handle, dest):
        manifest = super().fetch_artifacts(handle, dest)
        target = dest / DEV_PREDICTIONS_FILE
        target.write_bytes(_PREDICTIONS)
        entry = ArtifactFile(
            path=DEV_PREDICTIONS_FILE, sha256=sha256_file(target), bytes=len(_PREDICTIONS)
        )
        manifest = manifest.model_copy(update={"files": [*manifest.files, entry]})
        (dest / MANIFEST_FILE).write_bytes(canonical_json(manifest.model_dump(mode="json")))
        if self._tamper:
            target.write_bytes(b"changed after the manifest")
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


def test_req_008_22_worker_lost_detected(bench) -> None:
    """REQ-008-22: `refresh` MUST fail a non-terminal job whose heartbeat is stale or missing,
    whatever the worker pid says, with reason `worker_lost`, settle its ledger at the reserved
    amount with `unreconciled` true, and write `cost.json`."""
    cancelled: list[str] = []

    class Spy(FakeBackend):
        def cancel(self, handle):
            cancelled.append(handle.handle_id)
            raise SubledgerError(ErrorCode.E_JOB_NOT_FOUND, "gone")  # errors are ignored

    fresh = bench.queue()
    assert refresh(bench.project, fresh.job_id).state is JobState.QUEUED
    for stale in (True, False):
        record = bench.queue()
        heartbeat = bench.project.paths().job_dir(record.job_id) / "heartbeat.json"
        if stale:
            old = utc_now_iso(lambda: datetime.now(UTC) - timedelta(seconds=60))
            pid = json.loads(heartbeat.read_bytes())["pid"]  # this very process: alive
            heartbeat.write_text(json.dumps({"pid": pid, "ts": old}), encoding="utf-8")
        else:
            heartbeat.unlink()
        lost = refresh(bench.project, record.job_id)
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

    # With a handle, the lost job's backend is asked to stop; its errors do not matter.
    class Holder(FakeBackend):
        def status(self, handle):
            raise KeyboardInterrupt  # the worker dies here, after `submit`

    record = bench.queue()
    with pytest.raises(KeyboardInterrupt):
        runner.run_worker(bench.project, record.job_id, Holder(), poll_interval_ms=1)
    (bench.project.paths().job_dir(record.job_id) / "heartbeat.json").unlink()
    refresh(bench.project, record.job_id, load=lambda *_args, **_kwargs: Spy())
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
    record = bench.submit(bench.spec(bench.new_run()), _WithPredictions())
    run_dir = bench.root / "runs" / record.run_id
    assert (record.state, record.artifacts_fetched) == (JobState.SUCCEEDED, True)
    assert (run_dir / "predictions.parquet").read_bytes() == _PREDICTIONS
    assert (run_dir / "artifacts" / "fake" / MANIFEST_FILE).is_file()
    assert len(seen) == 1
    assert "succeeded" not in seen[0]

    broken = bench.submit(bench.spec(bench.new_run()), _WithPredictions(tamper=True))
    assert (broken.state, broken.reason) == (JobState.FAILED, "artifact_hash_mismatch")
    assert not (bench.root / "runs" / broken.run_id / "predictions.parquet").exists()
