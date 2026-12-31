"""What every operation on a project needs: the project, the task, the binding and redaction."""

import os
import re
from collections.abc import Sequence
from pathlib import Path

from subledger.core.errors import ErrorCode, OpFailure, SubledgerError, WarningItem
from subledger.storage.project import Project
from subledger.storage.records import FrozenControls
from subledger.storage.runs import RunRecord, RunStore
from subledger.taskspec.files import read_task_bytes
from subledger.taskspec.loader import (
    TaskSpecError,
    TaskSpecIssue,
    TaskSpecIssues,
    load_task_bytes,
)
from subledger.taskspec.models import TaskSpec

__all__ = [
    "bound_controls",
    "isolation_tier",
    "load_task",
    "open_project",
    "project_start",
    "redacted",
    "require_normal_run",
    "run_of_task",
]

_TASK_NAME = re.compile(r"[a-z][a-z0-9-]{1,62}")
_RUN_ID = re.compile(r"run_[0-9a-f]{16}")


def project_start(flag: Path | None) -> Path | None:
    """Return the flag, else `SUBLEDGER_PROJECT`, else None (search from the working directory)."""
    if flag is not None:
        return flag
    env = os.environ.get("SUBLEDGER_PROJECT")
    return Path(env) if env else None


def open_project(flag: Path | None) -> Project:
    return Project.open(project_start(flag))


def isolation_tier(project: Project, task: str) -> str:
    """`pending`, `T0` or `T1` for a task (ADR-017)."""
    store = project.protected()
    state = store.holdout_state(task).carve_state
    if state == "pending":
        return "pending"
    record = store.carve_record(task)
    return (
        "T1" if state == "complete" and record is not None and store.sealed_matches(task) else "T0"
    )


def load_task(project: Project, name: str) -> TaskSpec:
    """Load `tasks/<name>/task.yaml`. Issues carry a pointer and a code, never a value."""
    path = project.paths().task_dir(name) / "task.yaml" if _TASK_NAME.fullmatch(name) else None
    data = None
    if path is not None and not path.is_dir():
        data = read_task_bytes(path, root=project.root, store=project.protected().root)
    if data is None:
        raise SubledgerError(ErrorCode.E_TASK_NOT_FOUND, "No task with that name in this project.")
    try:
        return load_task_bytes(data, name)
    except TaskSpecError as err:
        # An issue message can quote a value, for example a class name (REQ-013-35).
        issues = [TaskSpecIssue(path=i.path, code=i.code, message=i.code) for i in err.issues]
        message = f"The task file failed validation with {len(issues)} issue(s)."
        raise OpFailure.from_error(
            SubledgerError(err.code, message), TaskSpecIssues(issues=issues)
        ) from None


def bound_controls(
    project: Project, spec: TaskSpec, dataset_ids: Sequence[str] = ()
) -> FrozenControls:
    """Require a completed carve, then check the binding (REQ-013-16, REQ-013-36).

    Every operation that reads, trains on, scores or writes data calls this first.
    """
    store = project.protected()
    state = store.holdout_state(spec.name)
    if state.carve_state != "complete" or state.frozen is None:
        message = (
            "The carve of this task is pending; resume it with data carve --resume."
            if state.carve_state == "pending"
            else "This task has no completed data carve."
        )
        raise SubledgerError(ErrorCode.E_HOLDOUT_NOT_LOCKED, message)
    dataset_id = None
    if dataset_ids:
        carved = state.frozen.dataset_id
        dataset_id = carved if carved in dataset_ids else dataset_ids[0]
    store.check_binding(
        spec.name, privacy_class=spec.privacy.privacy_class.value, dataset_id=dataset_id
    )
    return state.frozen


def run_of_task(project: Project, task: str, run_id: str) -> RunRecord:
    if _RUN_ID.fullmatch(run_id) is None:
        raise SubledgerError(ErrorCode.E_RUN_NOT_FOUND, "No run with that id in this project.")
    record = RunStore(project).get(run_id)
    if record.task != task:
        raise SubledgerError(ErrorCode.E_VALIDATION, "The run does not belong to this task.")
    return record


def require_normal_run(record: RunRecord) -> None:
    """Refuse a run that only holds jobs, such as a replay (REQ-016-05).

    Every operation that scores, promotes or serves a run calls this before any quota charge.
    """
    if record.config.get("purpose") not in (None, "normal"):
        message = "This run cannot be scored, promoted or used to predict."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)


def redacted(warnings: Sequence[WarningItem], privacy_class: str) -> list[WarningItem]:
    """For `local_only`, keep warning codes only: a message can name a column or a class."""
    if privacy_class != "local_only":
        return list(warnings)
    return [WarningItem(code=w.code, message=w.code) for w in warnings]
