"""The detached worker process: `python -m subledger.jobs.worker --project R --job J`.

SIGTERM asks it to stop the job, like the `cancel` marker. Windows has no such signal: there the
marker is the polite way and ending the process tree is the other.
"""

import argparse
import os
import signal
import sys
import threading
from collections.abc import Sequence
from pathlib import Path

from subledger.backends.registry import load_backend
from subledger.core import SubledgerError
from subledger.jobs import store
from subledger.jobs.models import JobState
from subledger.jobs.runner import failure_reason, run_worker
from subledger.storage.project import Project

__all__ = ["main"]


def main(argv: Sequence[str]) -> int:
    """Run one job to its end. Exit 1 when its backend cannot be loaded."""
    parser = argparse.ArgumentParser(prog="subledger.jobs.worker")
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--job", required=True)
    arguments = parser.parse_args(argv)
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda _number, _frame: stop.set())
    project = Project.open(arguments.project)
    job = store.load_job(project, arguments.job)
    store.write_heartbeat(job, os.getpid())  # loading a backend can be slow
    try:
        backend = load_backend(job.spec.backend, project_root=project.root)
    except SubledgerError as err:
        store.move(job, JobState.FAILED, reason=failure_reason(err))
        return 1
    run_worker(project, job.job_id, backend, stop=stop)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
