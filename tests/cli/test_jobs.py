"""`run start` as jobs: what a finished job leaves, and `job events --follow`."""

import hashlib
import json
from pathlib import Path

import pytest

from subledger.backends.conformance import WORKER_GROUP
from tests.cli.conftest import TASK, LockedProject

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)


def _files(root: Path) -> dict[str, str]:
    found = (path for path in sorted(root.rglob("*")) if path.is_file())
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in found
    }


def _start(project: LockedProject) -> tuple[str, str]:
    result = project.run("run", "start", "--task", TASK, "--dataset", project.dataset_id)
    assert result.code == 0, result.stdout
    return result.envelope["run_id"], result.envelope["job_id"]


def test_req_013_17_artifacts_present_after_wait(locked) -> None:
    """REQ-013-17: After `job wait` returns ok for a `run start` job, the run's artifact manifest
    and `predictions.parquet` MUST exist, and a further `job status` call MUST change no file."""
    project = locked()
    run_id, job_id = _start(project)
    waited = project.run("job", "wait", job_id)
    assert waited.code == 0, waited.stdout
    assert waited.envelope["data"]["state"] == "succeeded"
    run_dir = project.root / "runs" / run_id
    assert (run_dir / "artifacts" / "tfidf_logreg" / "manifest.json").is_file()
    assert (run_dir / "predictions.parquet").is_file()
    before = _files(project.root)
    assert project.run("job", "status", job_id).code == 0
    assert _files(project.root) == before


def test_req_013_18_eval_needs_finished_job(locked) -> None:
    """REQ-013-18: `eval run` MUST fail with `E_JOB_NOT_FINISHED` when the run's job has not
    succeeded."""
    project = locked()
    args = ["--task", TASK, "--dataset", project.dataset_id, "--param", "no_such_parameter=1"]
    failed = project.run("run", "start", *args)
    assert failed.error_code == "E_VALIDATION", failed.stdout  # the backend's code, not the job's
    run_id = failed.envelope["run_id"]
    result = project.run("eval", "run", "--task", TASK, "--run", run_id)
    assert result.error_code == "E_JOB_NOT_FINISHED", result.stdout
    assert not (project.root / "runs" / run_id / "report.json").exists()


def test_req_013_23_follow_stream(locked) -> None:
    """REQ-013-23: `job events --follow --json` MUST print one envelope per event as it is read
    and a final envelope with `data.done = true` and the terminal state."""
    project = locked()
    _, job_id = _start(project)
    listed = project.run("job", "events", job_id).envelope["data"]["events"]
    followed = project.run("job", "events", job_id, "--follow")
    assert followed.code == 0, followed.stdout
    envelopes = [json.loads(line) for line in followed.stdout.splitlines()]
    assert [e["data"] for e in envelopes[:-1]] == listed
    assert all(e["ok"] and e["job_id"] == job_id for e in envelopes)
    assert envelopes[-1]["data"] == {"done": True, "state": "succeeded"}

    missing = project.run("job", "events", "job_0000000000000000", "--follow")
    assert missing.error_code == "E_JOB_NOT_FOUND", missing.stdout
