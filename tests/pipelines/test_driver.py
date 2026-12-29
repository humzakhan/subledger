"""The driver process of a background run, with stand-in steps. All data is synthetic."""

import json
import sys
from collections.abc import Callable, Generator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

import pytest

from subledger.backends.proc import is_locked, terminate_tree
from subledger.backends.registry import load_backend
from subledger.core import ErrorCode, SubledgerError
from subledger.jobs import store
from subledger.jobs.models import JobState
from subledger.jobs.runner import SubprocessRunner
from subledger.jobs.service import refresh
from subledger.pipelines import driver
from subledger.pipelines.driver import RunState
from tests.jobs.conftest import Bench, bench, plugin, until

__all__ = ["bench", "plugin"]

_ROW_TEXT = "SECRET ROW TEXT"
# A driver whose work is two stand-in steps, each held until `<project>/<name>.go` exists.
_DRIVER = """
import sys, time
from pathlib import Path
from subledger.jobs.service import wait_job
from subledger.pipelines import driver
from subledger.pipelines.registry import BUILTIN_BLOCKS
from subledger.pipelines.types import Block
from subledger.storage.project import Project

project, run_id, job_id = Project.open(Path(sys.argv[1])), sys.argv[2], sys.argv[3]
root, run_dir = project.root, project.root / "runs" / run_id

def hold(name):
    (root / (name + ".started")).touch()
    while not (root / (name + ".go")).exists():
        time.sleep(0.01)

def step(context, config, inputs):
    hold(inputs["name"])
    return {}

def work():
    if job_id != "-":
        wait_job(project, job_id, timeout_s=None)
    block = Block(next(iter(BUILTIN_BLOCKS.values())).descriptor, run=step)
    gate = lambda: driver.check_cancel(run_dir)
    run = driver.gated({"step": block}, gate)["step"].run
    for name in ("first", "second"):
        run(None, None, {"name": name})
    if (root / "fail").exists():
        raise ValueError("SECRET ROW TEXT")

hold("boot")
driver.drive(project, run_id, work, lambda: "{}")
"""


@dataclass(frozen=True)
class _Run:
    bench: Bench
    run_id: str

    @property
    def directory(self) -> Path:
        return self.bench.root / "runs" / self.run_id

    def file(self, name: str) -> Path:
        return self.bench.root / name

    def go(self, *names: str) -> None:
        for name in names:
            self.file(f"{name}.go").touch()

    def start(self, job_id: str = "-") -> None:
        argv = [sys.executable, "-P", "-c", _DRIVER, str(self.bench.root), self.run_id, job_id]
        driver.start_driver(self.directory, argv)

    def reached(self, name: str) -> None:
        until(lambda: self.file(f"{name}.started").exists())

    def state(self) -> RunState | None:
        return driver.run_state(self.bench.project, self.run_id)

    def cancel(self, grace_seconds: float = 45.0) -> tuple[RunState, bool]:
        return driver.cancel_run(self.bench.project, self.run_id, grace_seconds=grace_seconds)

    def asked(self) -> None:
        until((self.directory / "driver" / "cancel").exists)

    def outcome(self) -> dict[str, object]:
        return json.loads((self.directory / "driver" / "outcome.json").read_text("utf-8"))

    def kill(self) -> None:
        lock = self.directory / "driver" / "driver.lock"
        beat = store.read_beat(self.directory / "driver")
        if beat is not None and is_locked(lock):
            terminate_tree(beat[0], is_running=lambda: is_locked(lock), grace_seconds=0)
        until(lambda: not is_locked(lock))  # Windows frees the lock of a killed process late

    def gate_job(self) -> str:
        """A job of this run that trains until `<project>/gate` exists."""
        backend = load_backend("gate", project_root=self.bench.root)
        spec = self.bench.spec(self.run_id, backend="gate")
        return self.bench.submit(spec, backend, SubprocessRunner()).job_id


@pytest.fixture
def run(bench: Bench, plugin: Callable[[], None]) -> Generator[_Run]:
    plugin()
    made = _Run(bench, bench.new_run())
    yield made
    made.kill()


def _cancel_before_the_first_step(run: _Run) -> None:
    run.start()
    run.reached("boot")
    assert run.state() is RunState.QUEUED
    with ThreadPoolExecutor() as pool:
        first, second = pool.submit(run.cancel), pool.submit(run.cancel)  # two cancels
        run.asked()
        run.go("boot")
        assert {first.result()[0], second.result()[0]} == {RunState.CANCELLED}
    assert not run.file("first.started").exists()


def _cancel_between_steps(run: _Run) -> None:
    run.go("boot")
    run.start()
    run.reached("first")
    assert run.state() is RunState.RUNNING
    with ThreadPoolExecutor() as pool:
        cancel = pool.submit(run.cancel)
        run.asked()
        run.go("first", "second")
        assert cancel.result() == (RunState.CANCELLED, False)
    assert not run.file("second.started").exists()
    assert run.cancel() == (RunState.CANCELLED, True)


def _cancel_during_the_last_step(run: _Run) -> None:
    run.go("boot", "first")
    run.start()
    run.reached("second")
    with ThreadPoolExecutor() as pool:
        cancel = pool.submit(run.cancel)
        run.asked()
        run.go("second")
        assert cancel.result() == (RunState.CANCELLED, False)


def _cancel_during_a_job(run: _Run) -> None:
    run.go("boot", "first", "second")
    job_id = run.gate_job()
    run.start(job_id)
    until(lambda: run.state() is RunState.RUNNING)
    assert run.cancel() == (RunState.CANCELLED, False)
    assert refresh(run.bench.project, job_id).state is JobState.CANCELLED
    assert run.outcome()["reason"] is not None  # the driver cancelled its job and ended itself
    assert not run.file("first.started").exists()


def _cancel_a_driver_that_does_not_answer(run: _Run) -> None:
    run.go("boot")
    run.start()
    run.reached("first")  # the step never looks at the cancel marker
    assert run.cancel(grace_seconds=1) == (RunState.CANCELLED, False)
    until(lambda: not is_locked(run.directory / "driver" / "driver.lock"))


def _killed_driver_is_lost(run: _Run) -> None:
    run.go("boot")
    job_id = run.gate_job()
    run.start(job_id)
    until(lambda: run.state() is RunState.RUNNING)
    run.kill()
    assert run.state() is RunState.RUNNING  # not before the SPEC-008 time limit
    later = store.now() + timedelta(seconds=31)
    project = run.bench.project
    assert driver.run_state(project, run.run_id, now=lambda: later) is RunState.LOST
    assert refresh(project, job_id).state is JobState.CANCELLED
    assert run.cancel() == (RunState.LOST, True)


def _failed_step_leaves_no_message(run: _Run) -> None:
    run.go("boot", "first", "second")
    run.file("fail").touch()
    run.start()
    until(lambda: run.state() is RunState.FAILED)
    for path in (run.directory / "driver").iterdir():
        if not path.name.endswith(".lock"):
            assert _ROW_TEXT not in path.read_text("utf-8")


@pytest.mark.parametrize(
    "case",
    [
        _cancel_before_the_first_step,
        _cancel_between_steps,
        _cancel_during_the_last_step,
        _cancel_during_a_job,
        _cancel_a_driver_that_does_not_answer,
        _killed_driver_is_lost,
        _failed_step_leaves_no_message,
    ],
)
def test_req_015_31_cancel_and_lost_driver(case: Callable[[_Run], None], run: _Run) -> None:
    """REQ-015-31: `pipeline.cancel` MUST stop the current job and start no later step, and a
    driver that is killed MUST be shown as `lost`."""
    case(run)
    # a cancelled, failed or lost run has no dev metrics, so `eval.run` refuses it
    assert not (run.directory / "dev_metrics.json").exists()


def test_req_015_31_driver_that_cannot_start(run: _Run, monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-015-31: a driver that is killed MUST be shown as `lost`. One that never started is
    `failed` at once."""

    def refuse(*_: object, **__: object) -> None:
        raise OSError

    monkeypatch.setattr(driver, "spawn_detached", refuse)
    with pytest.raises(SubledgerError) as caught:
        run.start()
    assert caught.value.code is ErrorCode.E_BACKEND_UNAVAILABLE
    assert run.state() is RunState.FAILED
