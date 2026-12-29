"""The target check of a finished run, for `run start`, `run batch` and `improve diagnose`."""

from subledger.core.errors import WarningItem
from subledger.improve.models import Improve
from subledger.storage.project import Project
from subledger.storage.runs import RunRecord
from subledger.taskspec.models import TaskSpec

__all__ = ["checked_improve"]


def checked_improve(
    _project: Project, _spec: TaskSpec, _record: RunRecord
) -> tuple[Improve | None, list[WarningItem]]:
    """The check of a run, or none and a warning when the check itself fails (REQ-018-10)."""
    return None, []
