"""The detached worker (SPEC-008 section 1.6, ADR-015)."""

import subprocess
import sys

from subledger.jobs.events import StateEvent
from subledger.jobs.models import JobState
from subledger.jobs.service import refresh, wait_job

_STARTER = """
import sys
from pathlib import Path
from subledger.backends.base import JobSpec
from subledger.backends.registry import load_backend
from subledger.jobs.models import SubmitRequest
from subledger.jobs.runner import SubprocessRunner
from subledger.jobs.service import submit_job
from subledger.storage.project import Project
from subledger.taskspec.loader import load_task_file

project = Project.open(Path(sys.argv[1]))
task = load_task_file(project.paths().task_dir("classify-expense") / "task.yaml")
spec = JobSpec.model_validate_json(sys.stdin.read())
backend = load_backend(spec.backend, project_root=project.root)
request = SubmitRequest(run_id=spec.run_id, job_spec=spec)
print(submit_job(project, request, task, backend, SubprocessRunner()).data.job_id)
"""


def test_req_008_26_worker_outlives_starter(bench, plugin) -> None:
    """REQ-008-26: With `SubprocessRunner`, the worker MUST keep running after the process that
    started it exits, and the job MUST reach `succeeded` with its terminal event last in
    `events.jsonl`."""
    plugin()
    spec = bench.spec(bench.new_run(), backend="gate")
    done = subprocess.run(
        [sys.executable, "-c", _STARTER, str(bench.root)],
        input=spec.model_dump_json().encode("utf-8"),
        capture_output=True,
        check=False,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr.decode()
    job_id = done.stdout.decode().strip()
    # The starter has exited and the job has not: the gate is still shut.
    assert refresh(bench.project, job_id).state in (JobState.QUEUED, JobState.RUNNING)
    (bench.root / "gate").touch()
    record = wait_job(bench.project, job_id, timeout_s=60, poll_interval_ms=50)
    assert record.state is JobState.SUCCEEDED
    last = bench.events(record)[-1]
    assert isinstance(last, StateEvent)
    assert last.state is JobState.SUCCEEDED
