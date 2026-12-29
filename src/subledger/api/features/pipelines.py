"""`pipeline check` and `pipeline run` (SPEC-015 section 1.5)."""

from collections.abc import Sequence
from typing import Final

from subledger.api import pipelines
from subledger.api.features.common import Feature, Operation, command, operation, option, tool
from subledger.api.models import (
    CommandSpec,
    PipelineCheckResult,
    PipelineRequest,
    RunStartResult,
)

__all__ = ["FEATURE"]

_FILE: Final = option("--file", "path", "The pipeline file (YAML).", required=True)


def _operations(_commands: Sequence[CommandSpec]) -> tuple[tuple[str, Operation], ...]:
    return (
        operation("pipeline.check", PipelineRequest, PipelineCheckResult, pipelines.check),
        operation("pipeline.run", PipelineRequest, RunStartResult, pipelines.run, mutating=True),
    )


FEATURE = Feature(
    operations=_operations,
    commands=(
        command(
            "pipeline check",
            "pipeline.check",
            "Check a pipeline file of typed blocks and list its steps in run order. Trains and "
            "writes nothing. A refusal names each fault by rule and JSON pointer.",
            "pipeline-check-result",
            args=(_FILE,),
            errors=(3, 4),
        ),
        command(
            "pipeline run",
            "pipeline.run",
            "Check a pipeline file, then run its steps as one run and measure it on the dev "
            "split. Needs a completed `data carve`. Returns when the run is done, with the run id "
            "(run_...) that `eval run` needs.",
            "run-start-result",
            args=(_FILE,),
            mutating=True,
            errors=(3, 4, 5, 7, 8),
        ),
    ),
    tools=(
        tool(
            "pipeline_check",
            "pipeline.check",
            "pipeline check",
            "{file, project?}",
            "PipelineCheckResult",
            "Check a pipeline file of typed blocks and list its steps in run order. Trains and "
            "writes nothing.",
            milestone="M3",
        ),
        tool(
            "pipeline_run",
            "pipeline.run",
            "pipeline run",
            "{file, project?}",
            "RunStartResult",
            "Run a pipeline file as one run: check it, train its models on this machine and "
            "freeze them as one chain. file is the path of the pipeline file.",
            milestone="M3",
        ),
    ),
)
