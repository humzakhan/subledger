"""Background runs: the driver process with stand-in steps, then real pipeline runs.
All data is synthetic."""

import contextlib
import json
import sys
import traceback
from collections.abc import Callable, Generator, Mapping
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import timedelta
from functools import partial
from pathlib import Path

import pytest

from subledger.api import pipelines as pipelines_module
from subledger.api import predict as predict_module
from subledger.api.predict import PredictRequest
from subledger.backends.base import BackendProtocol, JobSpec
from subledger.backends.conformance import WORKER_GROUP
from subledger.backends.proc import hold_lock, is_locked, terminate_tree
from subledger.backends.registry import load_backend
from subledger.core import ErrorCode, SubledgerError
from subledger.core.errors import RETRYABLE_CODES
from subledger.jobs import store
from subledger.jobs.models import JobState
from subledger.jobs.runner import SubprocessRunner
from subledger.jobs.service import list_jobs, refresh
from subledger.pipelines import driver
from subledger.pipelines.driver import RunState
from subledger.pipelines.executor import RunSetup
from subledger.storage.binding import user_data_dir
from subledger.storage.project import Project
from subledger.taskspec.models import TaskSpec
from tests.jobs.conftest import Bench, bench, plugin, until
from tests.pipelines.conftest import TASK, LockedProject, document, write_pipeline

__all__ = ["bench", "plugin"]

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

_ROW_TEXT = "SECRET ROW TEXT"
# A driver whose work is two stand-in steps, each held until `<project>/<name>.go` exists.
_DRIVER = """
import logging, os, sys, time, warnings
from pathlib import Path
from subledger.jobs.service import wait_job
from subledger.pipelines import driver
from subledger.storage.project import Project

project, run_id, job_id = Project.open(Path(sys.argv[1])), sys.argv[2], sys.argv[3]
root, run_dir = project.root, project.root / "runs" / run_id

def hold(name):
    (root / (name + ".started")).touch()
    while not (root / (name + ".go")).exists():
        time.sleep(0.01)

def work():
    if (root / "noisy").exists():
        text = "SECRET ROW TEXT"
        print(text, flush=True)
        print(text, file=sys.stderr, flush=True)
        warnings.warn(text)
        logging.getLogger("library").error(text)
        os.write(1, text.encode())  # as native code does
        os.write(2, text.encode())
    if job_id != "-":
        wait_job(project, job_id, timeout_s=None)
    for name in ("first", "second"):
        driver.check_cancel(run_dir)  # where the executor asks before each step
        hold(name)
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
        driver.start_driver(self.directory, argv, {})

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


def _a_silent_driver_is_ended(run: _Run) -> None:
    run.go("boot")
    run.start()
    run.reached("first")  # alive, and held here for ever
    lock = run.directory / "driver" / "driver.lock"
    later = store.now() + timedelta(seconds=90)
    assert driver.run_state(run.bench.project, run.run_id, now=lambda: later) is RunState.LOST
    until(lambda: not is_locked(lock), 30)


def _library_noise_stays_out_of_the_log(run: _Run) -> None:
    run.go("boot", "first", "second")
    run.file("noisy").touch()
    run.start()
    lock = run.directory / "driver" / "driver.lock"
    until(lambda: run.state() is RunState.DONE and not is_locked(lock))
    assert _ROW_TEXT not in (run.directory / "driver" / "driver.log").read_text("utf-8")
    (run.directory / "dev_metrics.json").unlink()  # the one case that ends as done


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
        _a_silent_driver_is_ended,
        _library_noise_stays_out_of_the_log,
    ],
)
def test_req_015_31_cancel_and_lost_driver(case: Callable[[_Run], None], run: _Run) -> None:
    """REQ-015-31: `pipeline.cancel` MUST stop the current job and start no later step, and a
    driver that is killed MUST be shown as `lost`."""
    case(run)
    # a cancelled, failed or lost run has no dev metrics, so `eval.run` refuses it
    assert not (run.directory / "dev_metrics.json").exists()


def test_req_015_31_the_first_final_state_stays(run: _Run, monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-015-31: a driver that is killed MUST be shown as `lost`. A cancel that comes to
    record its own state later does not change that."""
    run.go("boot")
    run.start()
    run.reached("first")  # the step never looks at the cancel marker
    later = store.now() + timedelta(seconds=90)
    real = driver._end_process

    def kill_then_another_reader_looks(run_dir: Path) -> None:
        monkeypatch.setattr(driver, "_end_process", real)
        real(run_dir)
        assert driver.run_state(run.bench.project, run.run_id, now=lambda: later) is RunState.LOST

    monkeypatch.setattr(driver, "_end_process", kill_then_another_reader_looks)

    assert run.cancel(grace_seconds=1) == (RunState.LOST, False)
    assert run.state() is RunState.LOST


def test_req_015_31_a_failure_that_cannot_be_recorded_shows_no_message(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-31: a driver that dies is shown as `lost`. When it dies because the end of a failed
    run cannot be written, the traceback in `driver.log` MUST NOT hold the message of the step."""
    run_id = bench.new_run()
    (bench.root / "runs" / run_id / "driver").mkdir()

    def work() -> None:
        raise ValueError(_ROW_TEXT)

    def full_disk(*_: object) -> None:
        raise OSError("no space")

    monkeypatch.setattr(driver, "_end", full_disk)
    with pytest.raises(OSError, match="no space") as caught:
        driver.drive(bench.project, run_id, work, lambda: "{}")
    assert _ROW_TEXT not in "".join(traceback.format_exception(caught.value))


@pytest.mark.parametrize("end", [RunState.CANCELLED, RunState.LOST])
def test_req_015_31_a_run_ended_while_measuring_publishes_nothing(
    bench: Bench, end: RunState
) -> None:
    """REQ-015-31: `pipeline.cancel` MUST stop the run, and a lost driver is shown as `lost`.
    Both hold when they come while the dev metrics are being made."""
    run_id = bench.new_run()
    directory = bench.root / "runs" / run_id
    (directory / "driver").mkdir()

    def measure() -> str:
        if end is RunState.LOST:
            driver._end(directory, end)  # what another reader records
        else:
            (directory / "driver" / "cancel").touch()
        return "{}"

    assert driver.drive(bench.project, run_id, lambda: None, measure) is end
    assert not (directory / "dev_metrics.json").exists()


def test_req_015_31_four_background_runs_at_most(bench: Bench) -> None:
    """REQ-015-31: a background run is one that can be cancelled. At most four of a project are
    active: the fifth is refused, and can be tried again."""
    with driver.attended(bench.root / "runs" / bench.new_run()):  # a foreground run: not counted
        runs = [bench.root / "runs" / bench.new_run() for _ in range(4)]
        for directory in runs:
            with driver.background_slot(bench.project):
                driver._announce(directory, background=True)

        with pytest.raises(SubledgerError) as caught, driver.background_slot(bench.project):
            pytest.fail("a fifth run got a place")

        assert caught.value.code is ErrorCode.E_BACKEND_TRANSIENT
        assert caught.value.code in RETRYABLE_CODES
        assert "pipeline cancel" in (caught.value.hint or "")
        driver._end(runs[0], RunState.CANCELLED)
        with driver.background_slot(bench.project):
            pass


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


@contextlib.contextmanager
def _no_training_slot() -> Generator[None]:
    """Hold the machine's training lock, so that every `local-cpu` job stays `queued`."""
    path = user_data_dir() / "training.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    with hold_lock(path, wait_seconds=60) as taken:
        assert taken
        yield


@dataclass(frozen=True)
class _Project:
    made: LockedProject

    @property
    def project(self) -> Project:
        return Project.open(self.made.root)

    @property
    def pipeline(self) -> str:
        return str(write_pipeline(self.made.root, document(self.made.dataset_id)))

    def directory(self, run_id: str) -> Path:
        return self.made.root / "runs" / run_id

    def run(self, *options: str) -> str:
        result = self.made.run("pipeline", "run", "--file", self.pipeline, *options)
        assert result.code == 0, result.stdout
        return result.envelope["data"]["run_id"]

    def show(self, run_id: str) -> tuple[str, dict[str, str], dict[str, str | None]]:
        """The state of the run, of each step, and where each step was copied from."""
        result = self.made.run("pipeline", "show", "--run", run_id)
        assert result.code == 0, result.stdout
        data = result.envelope["data"]
        states = {step["step"]: step["state"] for step in data["steps"]}
        return data["state"], states, {s["step"]: s["reused_from"] for s in data["steps"]}

    def outputs(self, run_id: str) -> dict[str, object]:
        lock = json.loads((self.directory(run_id) / "pipeline.lock.json").read_bytes())
        return {name: step["outputs"] for name, step in lock["steps"].items()}

    def scored(self, run_id: str) -> str | None:
        """The error code of `eval run`, or None when the run was scored."""
        result = self.made.run("eval", "run", "--task", TASK, "--run", run_id)
        return None if result.code == 0 else result.error_code


@pytest.fixture
def made(locked: Callable[..., LockedProject]) -> Generator[_Project]:
    project = _Project(locked())
    yield project
    for run_dir in (project.made.root / "runs").glob("run_*"):
        lock = run_dir / "driver" / "driver.lock"
        beat = store.read_beat(run_dir / "driver")
        if beat is not None and is_locked(lock):  # a failed test leaves no driver behind
            terminate_tree(beat[0], is_running=lambda path=lock: is_locked(path), grace_seconds=0)


def _driven_here(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    """Start no driver process: keep its arguments, for the test to call `drive_run` itself."""
    kept: list[list[str]] = []
    real = pipelines_module.start_driver

    def start(run_dir: Path, argv: list[str], files: Mapping[str, bytes]) -> None:
        kept.append(argv[-2:])
        real(run_dir, [sys.executable, "-c", "pass"], files)

    monkeypatch.setattr(pipelines_module, "start_driver", start)
    return kept


def _checked_by(monkeypatch: pytest.MonkeyPatch, before: Callable[[RunSetup], None]) -> None:
    """Call `before` wherever the executor asks whether the run must stop."""
    real = pipelines_module.execute

    def execute(pipeline: object, setup: RunSetup, **rest: object) -> None:
        def check() -> None:
            before(setup)
            setup.check()

        real(pipeline, replace(setup, check=check), **rest)  # pyright: ignore[reportArgumentType]

    monkeypatch.setattr(pipelines_module, "execute", execute)


def _done(setup: RunSetup, step: str) -> bool:
    return (setup.run_dir / "steps" / step / "step.json").is_file()


def test_req_015_30_background_equals_foreground(made: _Project) -> None:
    """REQ-015-30: `pipeline.run` with `background` MUST return the run ID before the first step
    ends, and MUST give the same chain as a foreground run."""
    foreground = made.run()
    for record in made.directory(foreground).glob("steps/*/step.json"):
        record.unlink()  # nothing to copy: the background runs train for themselves

    with _no_training_slot():  # no training step can end while the two calls return
        runs = [made.run("--background"), made.run("--background")]  # two at once
        for run_id in runs:
            state, steps, _ = made.show(run_id)
            assert state in {"queued", "running"}
            assert steps["chain"] == "queued"
            assert made.scored(run_id) == "E_JOB_NOT_FINISHED"

    for run_id in runs:
        until(lambda run_id=run_id: made.show(run_id)[0] not in {"queued", "running"}, 180)
        state, steps, reused = made.show(run_id)
        assert (state, set(steps.values()), set(reused.values())) == ("done", {"done"}, {None})
        assert made.outputs(run_id) == made.outputs(foreground)
        assert made.scored(run_id) is None


def test_req_015_30_the_driver_runs_the_shown_plan(
    made: _Project, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-30: a background run MUST give the chain of the run that the caller asked for, so
    a driver whose plan differs ends `failed` with `E_PLAN_STALE`."""
    argv = _driven_here(monkeypatch)
    waiting = made.run("--background")
    made.run()  # another run finishes its steps meanwhile: the shown plan stays as it was
    pipelines_module.drive_run(argv[0])
    state, _, reused = made.show(waiting)
    assert (state, set(reused.values())) == ("done", {None})

    run_id = made.run("--background")
    facts = {
        "os": "linux",
        "arch": "other",
        "accelerator": "cpu",
        "accelerator_ready": True,
        "cpu_cores": 4,
        "ram_mb": 16_000,
        "ram_known": True,
        "vram_mb": None,
    }
    monkeypatch.setenv("SUBLEDGER_HARDWARE", json.dumps(facts))  # another machine, another plan

    pipelines_module.drive_run(argv[1])

    assert made.show(run_id)[0] == "failed"
    failed = json.loads((made.directory(run_id) / "failed.json").read_bytes())
    assert failed == {"code": "E_PLAN_STALE"}
    shown = made.made.run("pipeline", "show", "--run", run_id).envelope["data"]
    assert shown["error_code"] == "E_PLAN_STALE"
    assert not (made.directory(run_id) / "artifacts").exists()


def test_req_015_31_pipeline_cancel_stops_a_background_run(made: _Project) -> None:
    """REQ-015-31: `pipeline.cancel` MUST stop the current job and start no later step."""
    with _no_training_slot():
        run_id = made.run("--background")
        until(lambda: made.show(run_id)[1]["baselines"] == "running", 120)
        cancelled = made.made.run("pipeline", "cancel", "--run", run_id)
        assert cancelled.code == 0, cancelled.stdout
        assert cancelled.envelope["data"] == {"run_id": run_id, "state": "cancelled"}
        again = made.made.run("pipeline", "cancel", "--run", run_id)
        assert [w["code"] for w in again.envelope["warnings"]] == ["already_terminal"]

    state, steps, _ = made.show(run_id)
    assert (state, steps["baselines"], steps["model"]) == ("cancelled", "cancelled", "not_run")
    jobs = list_jobs(made.project, run_id)
    assert jobs
    assert {job.state for job in jobs} == {JobState.CANCELLED}
    refused = made.made.run("pipeline", "cancel", "--run", made.run())
    [error] = refused.envelope["errors"]
    assert (error["code"], "--background" in error["hint"]) == ("E_VALIDATION", True)


def test_req_015_31_a_run_cancelled_while_measuring_is_not_used(
    made: _Project, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-31: a cancelled run is never evaluated, and predicts nothing, even with every
    artifact written."""
    argv = _driven_here(monkeypatch)
    real = pipelines_module.rung_metrics

    def cancel_then_measure(spec: TaskSpec, rung: str, artifacts: Path, dev: Path) -> object:
        (artifacts.parent.parent / "driver" / "cancel").touch()
        return real(spec, rung, artifacts, dev)

    monkeypatch.setattr(pipelines_module, "rung_metrics", cancel_then_measure)
    run_id = made.run("--background")
    pipelines_module.drive_run(argv[0])

    def never(_: Path) -> None:
        pytest.fail("an artifact was loaded")

    monkeypatch.setattr(predict_module, "load_predictor", never)
    assert made.show(run_id)[0] == "cancelled"
    assert (made.directory(run_id) / "artifacts" / "chain").is_dir()
    assert made.scored(run_id) == "E_JOB_NOT_FINISHED"
    request = PredictRequest(task=TASK, run=run_id, input="{}", project=made.made.root)
    with pytest.raises(SubledgerError) as caught:
        predict_module.run_predict(request)
    assert caught.value.code is ErrorCode.E_JOB_NOT_FINISHED


def test_req_015_31_a_fifth_background_run_is_not_created(
    made: _Project, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-31: at most four background runs of a project are active at once."""
    _driven_here(monkeypatch)
    for _ in range(4):
        made.run("--background")

    refused = made.made.run("pipeline", "run", "--file", made.pipeline, "--background")

    assert refused.error_code == "E_BACKEND_TRANSIENT"
    assert len(list((made.made.root / "runs").glob("run_*"))) == 4


def test_req_015_31_a_cancel_stops_before_a_copied_step(
    made: _Project, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-31: `pipeline.cancel` MUST start no later step, one that would be copied too."""
    made.run()
    argv = _driven_here(monkeypatch)

    def cancel_after_the_baselines(setup: RunSetup) -> None:
        if _done(setup, "baselines"):
            (setup.run_dir / "driver" / "cancel").touch()

    _checked_by(monkeypatch, cancel_after_the_baselines)
    run_id = made.run("--background")
    pipelines_module.drive_run(argv[0])

    state, steps, reused = made.show(run_id)
    assert (state, steps["baselines"], steps["model"]) == ("cancelled", "done", "not_run")
    assert reused["baselines"] is not None
    assert not (made.directory(run_id) / "artifacts" / "model").exists()


class _Died(BaseException):
    """Stands for the death of the process: nothing handles it."""


def test_req_015_31_a_run_that_dies_between_two_steps_is_lost(
    made: _Project, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-31: a driver that is killed MUST be shown as `lost`. A foreground run too, and
    not while it still runs."""
    alive: list[RunState | None] = []

    def die_after_the_baselines(setup: RunSetup) -> None:
        if _done(setup, "baselines"):
            alive.append(driver.run_state(made.project, setup.run_dir.name))
            raise _Died

    _checked_by(monkeypatch, die_after_the_baselines)
    with pytest.raises(_Died):
        made.run()
    [run_dir] = (made.made.root / "runs").glob("run_*")

    later = store.now() + timedelta(seconds=31)
    monkeypatch.setattr(pipelines_module, "run_state", partial(driver.run_state, now=lambda: later))
    state, steps, _ = made.show(run_dir.name)

    assert alive == [RunState.RUNNING]
    assert (state, steps["baselines"], steps["model"]) == ("lost", "done", "not_run")
    assert made.scored(run_dir.name) == "E_JOB_NOT_FINISHED"


def test_req_015_32_rerun_after_cancel_is_scored(
    made: _Project, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-32: after a cancel, running the same file again MUST make a new run that reuses
    the finished steps and that `eval.run` accepts."""
    argv = _driven_here(monkeypatch)
    real = pipelines_module.run_job
    requests: list[Future[tuple[RunState, bool]]] = []

    def run_job(project: Project, job: JobSpec, spec: TaskSpec, backend: BackendProtocol) -> str:
        if job.method != "tfidf_logreg" or requests:
            return real(project, job, spec, backend)
        with _no_training_slot():  # the job waits, so the cancel reaches it
            requests.append(pool.submit(driver.cancel_run, project, job.run_id))
            until((made.directory(job.run_id) / "driver" / "cancel").exists)
            return real(project, job, spec, backend)

    monkeypatch.setattr(pipelines_module, "run_job", run_job)
    with ThreadPoolExecutor() as pool:
        first = made.run("--background")
        pipelines_module.drive_run(argv[0])
        assert requests[0].result() == (RunState.CANCELLED, False)
    state, steps, _ = made.show(first)
    assert (state, steps["baselines"], steps["model"]) == ("cancelled", "done", "cancelled")
    assert made.scored(first) == "E_JOB_NOT_FINISHED"

    second = made.run()

    state, steps, reused = made.show(second)
    assert (state, set(steps.values())) == ("done", {"done"})
    assert (reused["baselines"], reused["model"]) == (first, None)
    assert made.scored(second) is None
