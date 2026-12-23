"""The checks library (SPEC-005)."""

from collections.abc import Mapping, Sequence

from subledger.checks.base import Target
from subledger.checks.runner import CheckItem, run_checks
from subledger.core.types import JsonValue
from subledger.taskspec.models import TaskSpec

__all__ = ["run_default_checks"]


def run_default_checks(task: TaskSpec, outputs: Sequence[Mapping[str, JsonValue]]) -> list[bool]:
    """Say, per model output, whether every check of the `output` target passed (REQ-005-21).

    An output is the object of `output_schema`. An output that does not pass goes to review.
    """
    items = [
        CheckItem(row_ref=str(number), input={}, value=dict(output))
        for number, output in enumerate(outputs)
    ]
    rows, _ = run_checks(task, Target.OUTPUT, items, {})
    return [row.ok for row in rows]
