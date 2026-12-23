"""Process control and the one-training-job rule (REQ-008-32, REQ-008-33)."""

import os
import sys

from subledger.backends.proc import is_locked, terminate_tree
from subledger.jobs.models import JobState
from subledger.jobs.runner import SubprocessRunner
from subledger.jobs.service import cancel_job, refresh, wait_job
from subledger.testing.fake_backend import FakeBackend
from tests.jobs.conftest import until


def _gone(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    return False


def test_req_008_32_detach_and_cancel_tree(bench, plugin) -> None:
    """REQ-008-32: The worker MUST start with `python -m subledger.jobs.worker` as a new process
    (never `fork`), detached on Linux, macOS and Windows, and `cancel` MUST end its whole process
    tree on each; event and lock writes MUST work on Windows without `fcntl`."""
    plugin()
    (bench.root / "hang").touch()  # this backend ignores `cancel` and starts a child of its own
    spec = bench.spec(bench.new_run(), backend="slow")
    record = bench.submit(spec, FakeBackend(), SubprocessRunner())
    job_dir = bench.project.paths().job_dir(record.job_id)
    child = bench.root / "child.lock"
    until(lambda: JobState.RUNNING in bench.states(record) and is_locked(child))
    assert is_locked(job_dir / "worker.lock")
    assert record.worker_pid is not None

    result = cancel_job(bench.project, record.job_id, grace_seconds=1.0)
    assert result.data is not None
    assert result.data.state is JobState.CANCELLED
    until(lambda: not is_locked(job_dir / "worker.lock") and not is_locked(child), seconds=20)
    if sys.platform != "win32":  # the worker is reaped: not even a zombie answers to its pid
        until(lambda: _gone(record.worker_pid), seconds=20)


def test_req_008_33_one_training_job(bench) -> None:
    """REQ-008-33: At most one local training job MUST run at a time per machine; a second job
    MUST stay queued until the first is terminal or its worker is lost."""
    first_backend = FakeBackend(finish_after_polls=10**9)
    first = bench.queue(first_backend)
    second_backend = FakeBackend()
    one = bench.work_in_thread(first.job_id, first_backend)
    until(lambda: JobState.RUNNING in bench.states(first))
    second = bench.queue(second_backend)  # only now: nothing beats for a job with no worker
    two = bench.work_in_thread(second.job_id, second_backend)
    two.join(timeout=0.5)
    assert two.is_alive()
    assert bench.states(second) == [JobState.QUEUED]
    assert refresh(bench.project, second.job_id).state is JobState.QUEUED

    cancel_job(bench.project, first.job_id)
    one.join(timeout=60)
    assert wait_job(bench.project, second.job_id, timeout_s=60).state is JobState.SUCCEEDED
    two.join(timeout=60)


def test_req_008_33_lost_worker_frees_the_training_slot(bench, plugin) -> None:
    """REQ-008-33: At most one local training job MUST run at a time per machine; a second job
    MUST stay queued until the first is terminal or its worker is lost."""
    plugin()  # the `gate` backend runs until it is told otherwise
    spec = bench.spec(bench.new_run(), backend="gate")
    first = bench.submit(spec, FakeBackend(), SubprocessRunner())
    lock = bench.project.paths().job_dir(first.job_id) / "worker.lock"
    until(lambda: JobState.RUNNING in bench.states(first))
    backend = FakeBackend()
    second = bench.queue(backend)
    two = bench.work_in_thread(second.job_id, backend)
    two.join(timeout=0.5)
    assert bench.states(second) == [JobState.QUEUED]

    assert first.worker_pid is not None
    terminate_tree(first.worker_pid, is_running=lambda: is_locked(lock), grace_seconds=0)
    two.join(timeout=60)
    assert not two.is_alive()
    assert bench.states(second)[-1] is JobState.SUCCEEDED
    assert bench.states(first)[-1] is JobState.RUNNING  # nothing ended the first job
