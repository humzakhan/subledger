"""Projects: `project init`."""

from collections.abc import Sequence

from subledger.api import project
from subledger.api.features.common import (
    Feature,
    Operation,
    argument,
    command,
    operation,
    option,
    tool,
)
from subledger.api.models import CommandSpec, ProjectInfo, ProjectInitRequest

__all__ = ["FEATURE"]


def _operations(_commands: Sequence[CommandSpec]) -> tuple[tuple[str, Operation], ...]:
    return (
        operation(
            "project.init", ProjectInitRequest, ProjectInfo, project.init_project, mutating=True
        ),
    )


FEATURE = Feature(
    operations=_operations,
    commands=(
        command(
            "project init",
            "project.init",
            "Create a new project (one set of books) in PATH, with its protected store outside it. "
            "Run this first; then add tasks/<task>/task.yaml.",
            "project-info",
            args=(
                argument("PATH", "path", "Directory to create the project in."),
                option("--name", "str", "Project name. Default: the directory name."),
                option("--budget-usd", "str", "Total spend cap in USD as a decimal string."),
                option("--eval-quota", "int", "How many holdout evaluations a task may run."),
                option("--min-cell-size", "int", "Smallest group size a report may show."),
            ),
            mutating=True,
        ),
    ),
    tools=(
        tool(
            "project_init",
            "project.init",
            "project init",
            "{path, name?}",
            "ProjectInfo",
            "Create a project directory. Then add tasks/<task>/task.yaml.",
        ),
    ),
)
