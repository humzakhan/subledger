"""Read `task.yaml` into a `TaskSpec` and collect every issue (SPEC-003 sections 1.4 and 1.5)."""

from pathlib import Path

from pydantic import BaseModel, ConfigDict

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.taskspec.models import TaskSpec

__all__ = [
    "TaskSpecError",
    "TaskSpecIssue",
    "TaskSpecIssues",
    "load_task_file",
    "spec_hash",
    "validate_task_file",
]


class TaskSpecIssue(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    path: str  # JSON pointer, e.g. "/gate/floors/macro_f1"
    code: str  # an issue code of SPEC-003 section 1.4
    message: str


class TaskSpecIssues(BaseModel):
    """Every issue of a file, as the `data` of a failed operation."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    issues: list[TaskSpecIssue]


class TaskSpecError(SubledgerError):
    """What `load_task_file` raises. `code` is chosen by SPEC-003 section 1.5.

    An operation returns the issues with `OpFailure.from_error(err, TaskSpecIssues(...))`.
    """

    def __init__(self, code: ErrorCode, message: str, issues: list[TaskSpecIssue]) -> None:
        super().__init__(code, message)
        self.issues = issues


def load_task_file(path: Path) -> TaskSpec:
    """Return the spec in `path`, or raise `TaskSpecError` with all issues."""
    raise NotImplementedError


def validate_task_file(path: Path) -> list[TaskSpecIssue]:
    """Return every issue of the file; [] means valid. Never raises for content problems."""
    raise NotImplementedError


def spec_hash(spec: TaskSpec) -> str:
    """Return the content id (`ts_...`) of a spec."""
    raise NotImplementedError
