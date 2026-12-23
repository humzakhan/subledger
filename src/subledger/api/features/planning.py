"""Training runs: `run start`."""

from collections.abc import Sequence

from subledger.api import run
from subledger.api.features.common import (
    TASK_OPTION,
    Feature,
    Operation,
    command,
    operation,
    option,
    tool,
)
from subledger.api.models import CommandSpec, RunStartRequest, RunStartResult

__all__ = ["FEATURE"]


def _operations(_commands: Sequence[CommandSpec]) -> tuple[tuple[str, Operation], ...]:
    return (operation("run.start", RunStartRequest, RunStartResult, run.start_run, mutating=True),)


FEATURE = Feature(
    operations=_operations,
    commands=(
        command(
            "run start",
            "run.start",
            "Train the four rungs of a carved task and measure them on the dev split. Needs a "
            "completed `data carve` and the dataset id it returned. Returns when training is done, "
            "with the run id (run_...) that `eval run` and `predict run` need.",
            "run-start-result",
            args=(
                TASK_OPTION,
                option(
                    "--dataset",
                    "str",
                    "Dataset id (ds_...) to train on. Repeatable.",
                    required=True,
                    repeatable=True,
                ),
                option("--backend", "str", "Training backend. Default: local-cpu."),
                option("--seed", "int", "Random seed. Default: 1337."),
                option(
                    "--param",
                    "str",
                    "Backend parameter as KEY=VALUE (int, str or bool). Repeatable.",
                    repeatable=True,
                ),
            ),
            mutating=True,
            errors=(7, 8),
        ),
    ),
    tools=(
        tool(
            "task_run",
            "run.start",
            "run start",
            "{task, datasets, backend?, seed?, params?, project?}",
            "RunStartResult",
            "Train the models of a task on one or more datasets. params holds KEY=VALUE strings.",
        ),
    ),
)
