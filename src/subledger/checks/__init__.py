"""The checks library (SPEC-005)."""

from collections.abc import Mapping, Sequence

from subledger.core.types import JsonValue
from subledger.taskspec.models import TaskSpec

__all__ = ["run_default_checks"]


def run_default_checks(task: TaskSpec, outputs: Sequence[Mapping[str, JsonValue]]) -> list[bool]:
    """Say, per model output, whether every check that runs by default passed (REQ-005-21).

    No check is registered yet, so no output passes and each one goes to review.
    """
    return [False for _ in outputs]
