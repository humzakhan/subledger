"""The directory of one detached `local-cpu` job: how the backend and its worker talk.

The JSON files are written once, so no reader can block a writer on Windows. Windows may still
refuse to open one for a moment while its rename finishes, so reading it retries.

- `job.json`: what `fetch_artifacts` needs, written by `submit`. It holds no label and no row:
  the worker gets the `JobSpec` on stdin, and the class list goes only into the artifacts.
- `worker.lock`: held by the worker for its lifetime.
- `started.json`: the worker's process id, written once it holds the lock.
- `log.txt`: progress lines with counts only, appended by the worker.
- `done.json`: the terminal state, written last by the worker.
- `cancel`: present once `cancel` was called.
- `worker.log`: the worker's stdout and stderr.
"""

import time
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict

from subledger.backends.threshold import Decision
from subledger.core import atomic_write_bytes, canonical_json

__all__ = [
    "CANCEL_FILE",
    "LOCK_FILE",
    "WORKER_LOG_FILE",
    "Done",
    "Job",
    "Started",
    "append_log",
    "job_dir",
    "read_done",
    "read_job",
    "read_log",
    "read_started",
    "write_done",
    "write_job",
    "write_started",
]

_JOB_FILE: Final = "job.json"
_STARTED_FILE: Final = "started.json"
_LOG_FILE: Final = "log.txt"
_DONE_FILE: Final = "done.json"
CANCEL_FILE: Final = "cancel"
LOCK_FILE: Final = "worker.lock"
WORKER_LOG_FILE: Final = "worker.log"
_OPEN_WAIT_SECONDS: Final = 5.0


class Job(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    output_dir: str  # relative to the project root
    max_accepted_error: str


class Started(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    pid: int


class Done(BaseModel):
    """How the job ended. `dev` holds `(confidence, correct)` per dev row, in `row_id` order."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    state: Literal["succeeded", "failed"]
    message: str | None = None
    dev: list[tuple[float, bool]] = []
    decision: Decision | None = None  # of a rung that returns links, which counts units


def job_dir(project_root: Path, handle_id: str) -> Path:
    return project_root / ".subledger" / "backends" / "local-cpu" / handle_id


def _write(path: Path, model: BaseModel) -> None:
    atomic_write_bytes(path, canonical_json(model.model_dump(mode="json")))


def _read(path: Path) -> bytes | None:
    """The bytes of a write-once file, or None when it is not there."""
    if not path.is_file():
        return None
    deadline = time.monotonic() + _OPEN_WAIT_SECONDS
    while True:
        try:
            return path.read_bytes()
        except PermissionError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.01)


def write_job(directory: Path, job: Job) -> None:
    _write(directory / _JOB_FILE, job)


def read_job(directory: Path) -> Job | None:
    """Return None when the directory holds no job."""
    data = _read(directory / _JOB_FILE)
    return None if data is None else Job.model_validate_json(data)


def write_started(directory: Path, pid: int) -> None:
    _write(directory / _STARTED_FILE, Started(pid=pid))


def read_started(directory: Path) -> Started | None:
    data = _read(directory / _STARTED_FILE)
    return None if data is None else Started.model_validate_json(data)


def write_done(directory: Path, done: Done) -> None:
    _write(directory / _DONE_FILE, done)


def read_done(directory: Path) -> Done | None:
    data = _read(directory / _DONE_FILE)
    return None if data is None else Done.model_validate_json(data)


def append_log(directory: Path, line: str) -> None:
    with (directory / _LOG_FILE).open("a", encoding="utf-8", newline="\n") as log:
        log.write(f"{line}\n")


def read_log(directory: Path) -> list[str]:
    """Return the complete lines. A line still being written is left for the next read."""
    path = directory / _LOG_FILE
    return path.read_text(encoding="utf-8").split("\n")[:-1] if path.is_file() else []
