"""Improve: `improve diagnose` (SPEC-018 section 1.5)."""

from collections.abc import Sequence

from subledger.api import improving
from subledger.api.features.common import (
    RUN_OPTION,
    TASK_OPTION,
    Feature,
    Operation,
    command,
    operation,
    tool,
)
from subledger.api.models import CommandSpec
from subledger.improve.models import Improve

__all__ = ["FEATURE"]


def _operations(_commands: Sequence[CommandSpec]) -> tuple[tuple[str, Operation], ...]:
    return (
        operation(
            "improve.diagnose",
            improving.ImproveDiagnoseRequest,
            Improve,
            improving.diagnose_run,
        ),
    )


FEATURE = Feature(
    operations=_operations,
    commands=(
        command(
            "improve diagnose",
            "improve.diagnose",
            "Say whether a finished run meets the dev target and what to try next. Returns counts, "
            "rates. Label names show only for a task that is not local_only. Trains nothing.",
            "improve",
            args=(TASK_OPTION, RUN_OPTION),
            errors=(3, 4),
        ),
    ),
    tools=(
        tool(
            "improve_diagnose",
            "improve.diagnose",
            "improve diagnose",
            "{task, run, project?}",
            "Improve",
            "Say whether a finished run meets the dev target and what to try next. Returns counts, "
            "rates. Label names show only for a task that is not local_only. Trains nothing.",
            milestone="M1",
        ),
    ),
)
