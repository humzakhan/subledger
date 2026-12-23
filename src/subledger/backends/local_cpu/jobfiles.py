"""The directory of one detached `local-cpu` job: how the backend and its worker talk.

Every file is written once, so no reader can block a writer on Windows:

- `job.json`: the `JobSpec`, written by `submit`.
- `worker.lock`: held by the worker for its lifetime.
- `started.json`: the worker's process id, written once it holds the lock.
- `log.txt`: progress lines with counts only, appended by the worker.
- `done.json`: the terminal state, written last by the worker.
- `cancel`: present once `cancel` was called.
- `worker.log`: the worker's stdout and stderr.
"""

from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict

from subledger.backends.base import JobSpec
from subledger.core import atomic_write_bytes, canonical_json

__all__ = [
    "CANCEL_FILE",
    "LOCK_FILE",
    "WORKER_LOG_FILE",
    "Done",
    "Started",
    "append_log",
    "job_dir",
    "read_done",
    "read_log",
    "read_spec",
    "read_started",
    "write_done",
    "write_spec",
    "write_started",
]

_SPEC_FILE: Final = "job.json"
_STARTED_FILE: Final = "started.json"
_LOG_FILE: Final = "log.txt"
_DONE_FILE: Final = "done.json"
CANCEL_FILE: Final = "cancel"
LOCK_FILE: Final = "worker.lock"
WORKER_LOG_FILE: Final = "worker.log"


class Started(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    pid: int


class Done(BaseModel):
    """How the job ended. `dev` holds `(confidence, correct)` per dev row, in `row_id` order."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    state: Literal["succeeded", "failed"]
    message: str | None = None
    n_train: int = 0
    dev: list[tuple[float, bool]] = []


def job_dir(project_root: Path, handle_id: str) -> Path:
    return project_root / ".subledger" / "backends" / "local-cpu" / handle_id


def _write(path: Path, model: BaseModel) -> None:
    atomic_write_bytes(path, canonical_json(model.model_dump(mode="json")))


def write_spec(directory: Path, spec: JobSpec) -> None:
    _write(directory / _SPEC_FILE, spec)


def read_spec(directory: Path) -> JobSpec | None:
    """Return None when the directory holds no job."""
    path = directory / _SPEC_FILE
    return JobSpec.model_validate_json(path.read_bytes()) if path.is_file() else None


def write_started(directory: Path, pid: int) -> None:
    _write(directory / _STARTED_FILE, Started(pid=pid))


def read_started(directory: Path) -> Started | None:
    path = directory / _STARTED_FILE
    return Started.model_validate_json(path.read_bytes()) if path.is_file() else None


def write_done(directory: Path, done: Done) -> None:
    _write(directory / _DONE_FILE, done)


def read_done(directory: Path) -> Done | None:
    path = directory / _DONE_FILE
    return Done.model_validate_json(path.read_bytes()) if path.is_file() else None


def append_log(directory: Path, line: str) -> None:
    with (directory / _LOG_FILE).open("a", encoding="utf-8", newline="\n") as log:
        log.write(f"{line}\n")


def read_log(directory: Path) -> list[str]:
    """Return the complete lines. A line still being written is left for the next read."""
    path = directory / _LOG_FILE
    return path.read_text(encoding="utf-8").split("\n")[:-1] if path.is_file() else []
