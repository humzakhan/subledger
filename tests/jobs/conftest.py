"""A tiny project with one run for job tests. All data is the synthetic `testing.splits` fixture."""

import os
import sys
import textwrap
import threading
import time
from collections.abc import Callable, Generator
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from subledger.backends.base import MANIFEST_FILE, ArtifactFile, BackendProtocol, JobSpec
from subledger.backends.predictions import DEV_PREDICTIONS_FILE
from subledger.backends.proc import is_locked, terminate_tree
from subledger.core import canonical_json, sha256_file
from subledger.jobs.events import Event, StateEvent, read_events
from subledger.jobs.models import JobRecord, JobState, SubmitRequest
from subledger.jobs.runner import InlineRunner, run_worker
from subledger.jobs.service import cancel_job, submit_job
from subledger.storage.project import Project
from subledger.storage.runs import RunStore
from subledger.taskspec.loader import load_task_file, spec_hash
from subledger.taskspec.models import TaskSpec
from subledger.testing.fake_backend import FakeBackend
from subledger.testing.project import make_project, write_task
from subledger.testing.splits import write_split_pair

LABELS = ["meals", "office_supplies", "software", "travel", "utilities"]
PREDICTIONS = b"synthetic predictions"

# A process that holds the lock named by its first argument until it is killed.
HOLD_LOCK = (
    "import sys, time; from pathlib import Path; from subledger.backends.proc import hold_lock\n"
    "with hold_lock(Path(sys.argv[1]), wait_seconds=5) as taken:\n"
    "    if not taken:\n"
    "        sys.exit(1)\n"
    "    time.sleep(120)\n"
)

# A backend that a worker process can load through a real entry point. It trains nothing:
# a job runs until `<project>/gate` exists. With `<project>/hang`, `cancel` does nothing and
# `submit` also starts a plain child process that holds `<project>/child.lock`.
_PLUGIN = """
import subprocess
import sys
from pathlib import Path

from tests.jobs.conftest import Predicting

_CHILD = @HOLD_LOCK@


class GateBackend(Predicting):
    def __init__(self, root: Path) -> None:
        super().__init__(finish_after_polls=1)
        self._root = root

    def submit(self, job):
        handle = super().submit(job)
        if (self._root / "hang").exists():
            subprocess.Popen([sys.executable, "-c", _CHILD, str(self._root / "child.lock")])
        return handle

    def status(self, handle):
        if (self._root / "gate").exists():
            return super().status(handle)
        return super().status(handle).model_copy(update={"state": "running", "progress": None})

    def cancel(self, handle):
        if not (self._root / "hang").exists():
            super().cancel(handle)


class SlowBackend(GateBackend):
    def status(self, handle):
        status = super().status(handle)
        if (self._root / "hang").exists() and status.state == "cancelled":
            return status.model_copy(update={"state": "running"})
        return status
"""


class Predicting(FakeBackend):
    """The fake, with the dev predictions that a successful job hands over (REQ-008-27)."""

    def fetch_artifacts(self, handle, dest):
        manifest = super().fetch_artifacts(handle, dest)
        target = dest / DEV_PREDICTIONS_FILE
        target.write_bytes(PREDICTIONS)
        entry = ArtifactFile(
            path=DEV_PREDICTIONS_FILE, sha256=sha256_file(target), bytes=len(PREDICTIONS)
        )
        manifest = manifest.model_copy(update={"files": [*manifest.files, entry]})
        (dest / MANIFEST_FILE).write_bytes(canonical_json(manifest.model_dump(mode="json")))
        return manifest


@dataclass(frozen=True)
class Bench:
    project: Project
    task: TaskSpec
    submitted: list[str] = field(default_factory=list[str])

    @property
    def root(self) -> Path:
        return self.project.root

    def new_run(self) -> str:
        run_id = (
            RunStore(self.project).create(self.task.name, {"task": self.task.name}, None).run_id
        )
        write_split_pair(self.root / "runs" / run_id / "inputs")
        return run_id

    def spec(self, run_id: str, *, backend: str = "fake", method: str = "fake") -> JobSpec:
        inputs = self.root / "runs" / run_id / "inputs"
        return JobSpec(
            schema_version=1,
            run_id=run_id,
            task=self.task.name,
            task_version=self.task.version,
            task_spec_hash=spec_hash(self.task),
            privacy_class=self.task.privacy.privacy_class,
            backend=backend,
            base_model="none",
            method=method,
            params={
                "text_fields": "description",
                "label_field": "category",
                "labels_json": canonical_json(LABELS).decode(),
                "payee_field": "description",
                "max_accepted_error": "0.1",
            },
            dataset_hash="dh_synthetic",
            train_path=f"runs/{run_id}/inputs/train.parquet",
            dev_path=f"runs/{run_id}/inputs/dev.parquet",
            train_sha256=sha256_file(inputs / "train.parquet"),
            dev_sha256=sha256_file(inputs / "dev.parquet"),
            output_dir=f"runs/{run_id}/artifacts/{method}",
            seed=7,
            budget_cap_micro_usd=0,
        )

    def submit(self, spec: JobSpec, backend: BackendProtocol, runner=None) -> JobRecord:
        """Submit and, unless another runner is given, run the worker in this process."""
        result = submit_job(
            self.project,
            SubmitRequest(run_id=spec.run_id, job_spec=spec),
            self.task,
            backend,
            runner or InlineRunner(backend, poll_interval_ms=1),
        )
        assert isinstance(result.data, JobRecord)
        self.submitted.append(result.data.job_id)
        return result.data

    def end_jobs(self) -> None:
        """Leave no process behind, however far the test got."""
        for job_id in self.submitted:
            record = cancel_job(self.project, job_id, grace_seconds=0).data
            lock = self.project.paths().job_dir(job_id) / "worker.lock"
            # An ended job can still have a worker, one that stopped answering for instance.
            if record is not None and record.worker_pid is not None and is_locked(lock):
                terminate_tree(
                    record.worker_pid,
                    is_running=lambda path=lock: is_locked(path),
                    grace_seconds=0,
                )

    def queue(self, backend: BackendProtocol | None = None) -> JobRecord:
        """Submit with a runner that starts nothing, so the job stays `queued`."""
        return self.submit(self.spec(self.new_run()), backend or Predicting(), NullRunner())

    def work_in_thread(self, job_id: str, backend: BackendProtocol) -> threading.Thread:
        thread = threading.Thread(
            target=run_worker,
            args=(self.project, job_id, backend),
            kwargs={"poll_interval_ms": 10},
            daemon=True,
        )
        thread.start()
        return thread

    def events(self, record: JobRecord) -> list[Event]:
        return read_events(self.root / "runs" / record.run_id / "events.jsonl")

    def states(self, record: JobRecord) -> list[JobState]:
        return [
            event.state
            for event in self.events(record)
            if isinstance(event, StateEvent) and event.job_id == record.job_id
        ]


class NullRunner:
    def start(self, project_root: Path, job_id: str) -> int | None:
        return None


def until(done: Callable[[], bool], seconds: float = 60.0) -> None:
    deadline = time.monotonic() + seconds
    while not done():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.01)


@pytest.fixture
def bench(tmp_path: Path) -> Generator[Bench]:
    project = make_project(tmp_path)
    made = Bench(project, load_task_file(write_task(project)))
    yield made
    made.end_jobs()


@pytest.fixture
def plugin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[[], None]:
    """Install the `gate` and `slow` backends for this process and the workers it starts."""

    def install() -> None:
        home = tmp_path / "plugin"
        info = home / "subledger_job_plugin-1.0.dist-info"
        info.mkdir(parents=True)
        (home / "subledger_job_plugin.py").write_text(
            textwrap.dedent(_PLUGIN.replace("@HOLD_LOCK@", repr(HOLD_LOCK))), encoding="utf-8"
        )
        (info / "METADATA").write_text("Name: subledger-job-plugin\nVersion: 1.0\n", "utf-8")
        (info / "entry_points.txt").write_text(
            "[subledger.backends]\n"
            "gate = subledger_job_plugin:GateBackend\n"
            "slow = subledger_job_plugin:SlowBackend\n",
            "utf-8",
        )
        repo = Path(__file__).parents[2]  # the plugin imports `Predicting` from this file
        monkeypatch.setenv("PYTHONPATH", os.pathsep.join([str(home), str(repo)]))
        monkeypatch.syspath_prepend(str(home))
        monkeypatch.delitem(sys.modules, "subledger_job_plugin", raising=False)

    return install
