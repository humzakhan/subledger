"""Background pipeline runs (SPEC-015 section 1.8): one detached driver process for one run.

`runs/<run_id>/driver/` holds `driver.json`, `heartbeat.json`, `driver.lock`, `driver.log`, the
`cancel` marker, `state.lock` and, for a run that did not finish, `outcome.json`. The heartbeat,
the lost rule, the process helpers and the job cancel are those of `jobs`.

A run is done when it has `dev_metrics.json`. `drive` writes that file last, under `state.lock`,
and never after a cancel, a failure or a lost driver, so `eval.run` refuses those runs as it
refuses any run that has not finished. Nothing here writes the state of a step.
"""

import contextlib
import dataclasses
import json
import threading
import time
from collections.abc import Callable, Generator, Mapping, Sequence
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Final

from pydantic import BaseModel, ConfigDict, ValidationError

from subledger.backends.proc import hold_lock, is_locked, spawn_detached, terminate_tree
from subledger.core import ErrorCode, SubledgerError, UtcTimestamp, atomic_write_text, utc_now_iso
from subledger.jobs import store
from subledger.jobs.models import TERMINAL_JOB_STATES
from subledger.jobs.runner import beating, failure_reason
from subledger.jobs.service import cancel_job, is_stale, list_jobs
from subledger.pipelines.types import Block
from subledger.storage.project import Project
from subledger.storage.runs import RunStore

__all__ = [
    "RunState",
    "cancel_run",
    "check_cancel",
    "drive",
    "gated",
    "run_state",
    "start_driver",
]

_HOME: Final = "driver"
_DRIVER_FILE: Final = "driver.json"
_OUTCOME_FILE: Final = "outcome.json"
_CANCEL_FILE: Final = "cancel"
_DRIVER_LOCK: Final = "driver.lock"
_STATE_LOCK: Final = "state.lock"
_LOG_FILE: Final = "driver.log"
_METRICS_FILE: Final = "dev_metrics.json"
_FAILED_FILE: Final = "failed.json"  # of a foreground run
_LOCK_SECONDS: Final = 30.0
_POLL_SECONDS: Final = 0.05
# Longer than the grace a job gets and than the time a silent driver takes to be `lost`.
_CANCEL_SECONDS: Final = 45.0


class RunState(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"
    LOST = "lost"


class _Driver(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    created_at: UtcTimestamp


class _Outcome(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    state: RunState
    reason: str | None = None  # an exception class and code, never its message


def _read[T: BaseModel](path: Path, model: type[T]) -> T | None:
    deadline = time.monotonic() + _LOCK_SECONDS
    while True:
        try:
            return model.model_validate_json(path.read_bytes())
        except (FileNotFoundError, ValidationError):
            return None
        except PermissionError:  # Windows, while another process replaces the file
            if time.monotonic() >= deadline:
                raise
            time.sleep(_POLL_SECONDS)


@contextlib.contextmanager
def _state_lock(run_dir: Path) -> Generator[None]:
    with hold_lock(run_dir / _HOME / _STATE_LOCK, wait_seconds=_LOCK_SECONDS) as taken:
        if not taken:
            raise SubledgerError(ErrorCode.E_INTERNAL, "The run state is locked.")
        yield


def _ended(run_dir: Path) -> RunState | None:
    if (run_dir / _METRICS_FILE).is_file():
        return RunState.DONE
    outcome = _read(run_dir / _HOME / _OUTCOME_FILE, _Outcome)
    if outcome is not None:
        return outcome.state
    background = (run_dir / _HOME / _DRIVER_FILE).is_file()
    return RunState.FAILED if not background and (run_dir / _FAILED_FILE).is_file() else None


def _write_outcome(run_dir: Path, state: RunState, reason: str | None) -> None:
    document = _Outcome(state=state, reason=reason).model_dump(mode="json")
    store.write_file(run_dir / _HOME / _OUTCOME_FILE, document)


def _end(run_dir: Path, state: RunState, reason: str | None = None) -> tuple[RunState, bool]:
    """End the run as `state`, unless it has ended: the first writer wins."""
    with _state_lock(run_dir):
        ended = _ended(run_dir)
        if ended is not None:
            return ended, False
        _write_outcome(run_dir, state, reason)
    return state, True


def _cancel_jobs(project: Project, run_id: str, *, grace_seconds: float) -> None:
    for job in list_jobs(project, run_id):
        if job.state not in TERMINAL_JOB_STATES:
            cancel_job(project, job.job_id, grace_seconds=grace_seconds)


def _end_process(run_dir: Path) -> None:
    """End the process tree of a driver that still holds its lock."""
    lock = run_dir / _HOME / _DRIVER_LOCK
    beat = store.read_beat(run_dir / _HOME)
    # The held lock shows that the pid still names the driver.
    if beat is not None and is_locked(lock):
        terminate_tree(beat[0], is_running=lambda: is_locked(lock), grace_seconds=0)


def check_cancel(run_dir: Path) -> None:
    """`E_JOB_CANCELLED` once no more work of the run may start."""
    if (run_dir / _HOME / _CANCEL_FILE).exists() or _ended(run_dir) is not None:
        raise SubledgerError(ErrorCode.E_JOB_CANCELLED, "The run was cancelled.")


def _after[**P, R](check: Callable[[], None], function: Callable[P, R]) -> Callable[P, R]:
    def call(*args: P.args, **kwargs: P.kwargs) -> R:
        check()
        return function(*args, **kwargs)

    return call


def gated(blocks: Mapping[str, Block], check: Callable[[], None]) -> dict[str, Block]:
    """The blocks, each asking `check` before it works, so that a cancel stops the next step."""
    return {
        name: dataclasses.replace(
            block,
            run=None if block.run is None else _after(check, block.run),
            apply=None if block.apply is None else _after(check, block.apply),
        )
        for name, block in blocks.items()
    }


def start_driver(run_dir: Path, argv: Sequence[str]) -> None:
    """Start `argv`, which calls `drive` for this run, as a detached process."""
    home = run_dir / _HOME
    home.mkdir(exist_ok=True)
    store.write_file(home / _DRIVER_FILE, {"created_at": utc_now_iso(store.now)})
    try:
        process = spawn_detached(argv, log_path=home / _LOG_FILE)
    except OSError as err:
        code = ErrorCode.E_BACKEND_UNAVAILABLE
        atomic_write_text(run_dir / _FAILED_FILE, json.dumps({"code": code.value}) + "\n")
        _end(run_dir, RunState.FAILED, code.value)
        raise SubledgerError(code, "The run driver could not be started.") from err
    # Reaped here, so that a long-lived caller such as the MCP server collects no zombies.
    threading.Thread(target=process.wait, daemon=True).start()


@contextlib.contextmanager
def _stopping_jobs(project: Project, run_id: str, run_dir: Path) -> Generator[None]:
    """Cancel every job of the run once it is cancelled, also one submitted after the request."""
    done = threading.Event()

    def watch() -> None:
        while not done.wait(_POLL_SECONDS):
            if (run_dir / _HOME / _CANCEL_FILE).exists() or _ended(run_dir) is not None:
                # What fails now is tried again at the next turn.
                with contextlib.suppress(SubledgerError, OSError):
                    _cancel_jobs(project, run_id, grace_seconds=_CANCEL_SECONDS / 3)

    thread = threading.Thread(target=watch, daemon=True)
    thread.start()
    try:
        yield
    finally:
        done.set()
        thread.join()


def _publish(run_dir: Path, metrics: str) -> RunState:
    with _state_lock(run_dir):
        ended = _ended(run_dir)
        if ended is not None:
            return ended
        if (run_dir / _HOME / _CANCEL_FILE).exists():
            _write_outcome(run_dir, RunState.CANCELLED, None)
            return RunState.CANCELLED
        atomic_write_text(run_dir / _METRICS_FILE, metrics)
    return RunState.DONE


def drive(
    project: Project, run_id: str, work: Callable[[], None], measure: Callable[[], str]
) -> RunState:
    """The body of the driver process. `work` runs the steps and `measure` returns the text of
    `dev_metrics.json`: the caller passes both, as `pipelines` cannot import the scorer.

    A failure is recorded and not raised, so that no message reaches `driver.log`."""
    run_dir = RunStore(project).get(run_id).run_dir
    with hold_lock(run_dir / _HOME / _DRIVER_LOCK) as taken:
        if not taken:
            raise SubledgerError(ErrorCode.E_INTERNAL, "Another driver has this run.")
        with beating(run_dir / _HOME), _stopping_jobs(project, run_id, run_dir):
            try:
                check_cancel(run_dir)
                work()
                check_cancel(run_dir)
                return _publish(run_dir, measure())
            except Exception as err:  # noqa: BLE001 - every failure ends the run
                asked = (run_dir / _HOME / _CANCEL_FILE).exists()
                state = RunState.CANCELLED if asked else RunState.FAILED
                return _end(run_dir, state, failure_reason(err))[0]


def run_state(
    project: Project, run_id: str, *, now: Callable[[], datetime] = store.now
) -> RunState | None:
    """The state of a run, or None for a foreground run that has not ended. A driver that stopped
    reporting is `lost`, and what it left running is ended."""
    run_dir = RunStore(project).get(run_id).run_dir
    ended = _ended(run_dir)
    driver = _read(run_dir / _HOME / _DRIVER_FILE, _Driver)
    if ended is not None or driver is None:
        return ended
    beat = store.read_beat(run_dir / _HOME)
    seen = None if beat is None else beat[1]
    if not is_stale(seen, datetime.fromisoformat(driver.created_at), now()):
        return RunState.QUEUED if beat is None else RunState.RUNNING
    state, first = _end(run_dir, RunState.LOST)
    if first:
        _end_process(run_dir)
        _cancel_jobs(project, run_id, grace_seconds=0)
    return state


def cancel_run(
    project: Project, run_id: str, *, grace_seconds: float = _CANCEL_SECONDS
) -> tuple[RunState, bool]:
    """Ask the driver to stop, and end it after the grace period. Return the state of the run and
    whether it had ended before the request."""
    run_dir = RunStore(project).get(run_id).run_dir
    if run_state(project, run_id) is None and not (run_dir / _HOME / _DRIVER_FILE).is_file():
        raise SubledgerError(ErrorCode.E_VALIDATION, "This run has no background driver.")
    (run_dir / _HOME).mkdir(exist_ok=True)
    with _state_lock(run_dir):
        ended = _ended(run_dir)
        if ended is None:
            (run_dir / _HOME / _CANCEL_FILE).touch()
    if ended is not None:
        _cancel_jobs(project, run_id, grace_seconds=0)
        return ended, True
    deadline = time.monotonic() + grace_seconds
    while (state := run_state(project, run_id)) in (RunState.QUEUED, RunState.RUNNING):
        if time.monotonic() >= deadline:
            _end_process(run_dir)
            state = _end(run_dir, RunState.CANCELLED)[0]
            break
        time.sleep(_POLL_SECONDS)
    _cancel_jobs(project, run_id, grace_seconds=0)
    assert state is not None  # noqa: S101 - a run with a driver always has a state
    return state, False
