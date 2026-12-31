"""Improve: `improve diagnose` (SPEC-018 section 1.5)."""

from collections.abc import Sequence
from typing import Final

from subledger.api import improving
from subledger.api.features.common import (
    RUN_OPTION,
    TASK_OPTION,
    Feature,
    Operation,
    command,
    operation,
    option,
    tool,
)
from subledger.api.models import CommandSpec
from subledger.improve.models import Improve

__all__ = ["FEATURE"]

_SUMMARY: Final = (
    "Say whether a finished run meets the dev target and what to try next. Returns counts, "
    "rates. Label names show only for a task that is not local_only. For a replay run it gives "
    "person steps from the counts of one entry, as development evidence only. Trains nothing."
)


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
            _SUMMARY,
            "improve",
            args=(
                TASK_OPTION,
                RUN_OPTION,
                option(
                    "--entry", "str", "Replay run only: the entry name. Default: the reference."
                ),
            ),
            errors=(3, 4, 7),
        ),
    ),
    tools=(
        tool(
            "improve_diagnose",
            "improve.diagnose",
            "improve diagnose",
            "{task, run, entry?, project?}",
            "Improve",
            _SUMMARY,
            milestone="M1",
        ),
    ),
)
