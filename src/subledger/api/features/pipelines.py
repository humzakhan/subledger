"""The pipeline and block operations (SPEC-015 sections 1.5 and 1.6)."""

from collections.abc import Sequence
from typing import Final

from subledger.api import pipelines
from subledger.api.features.common import (
    RUN_OPTION,
    Feature,
    Operation,
    argument,
    command,
    flag,
    operation,
    option,
    tool,
)
from subledger.api.models import CommandSpec, PipelineRequest, RunStartResult
from subledger.pipelines.reports import BlockListResult, BlockShowResult

__all__ = ["FEATURE"]

_FILE: Final = option("--file", "path", "The pipeline file (YAML).", required=True)


def _operations(_commands: Sequence[CommandSpec]) -> tuple[tuple[str, Operation], ...]:
    return (
        operation("block.list", pipelines.BlockListRequest, BlockListResult, pipelines.list_blocks),
        operation("block.show", pipelines.BlockShowRequest, BlockShowResult, pipelines.show_block),
        operation("pipeline.check", PipelineRequest, pipelines.PipelinePlanResult, pipelines.check),
        operation(
            "pipeline.run",
            pipelines.PipelineRunRequest,
            RunStartResult,
            pipelines.run,
            mutating=True,
        ),
        operation(
            "pipeline.show",
            pipelines.PipelineShowRequest,
            pipelines.PipelineStateResult,
            pipelines.show,
        ),
        operation(
            "pipeline.cancel",
            pipelines.PipelineCancelRequest,
            pipelines.PipelineCancelResult,
            pipelines.cancel,
            mutating=True,
        ),
    )


_CHECK: Final = (
    "Check a pipeline file of typed blocks and plan it: its steps in run order, which of them "
    "would be reused, and the plan_hash. Trains nothing and makes no run. A refusal names each "
    "fault by rule and JSON pointer."
)
_LIST: Final = (
    "List the blocks a pipeline can use, with the types of their inputs and outputs, and how to "
    "write a pipeline file."
)
_SHOW_BLOCK: Final = "Show one block: its ports, its config schema and one valid example step."
_SHOW_RUN: Final = (
    "Show the state of a pipeline run, and the state, reuse and output hashes of each step."
)
_CANCEL: Final = (
    "Cancel a background pipeline run: stop its current job and start no later step. Running the "
    "file again reuses the steps that finished."
)

FEATURE = Feature(
    operations=_operations,
    commands=(
        command(
            "block list",
            "block.list",
            _LIST,
            "block-list-result",
            args=(
                option("--shape", "str", "Only blocks of this task shape."),
                option("--accepts", "str", "Only blocks with an input of this type."),
                option("--gives", "str", "Only blocks with an output of this type."),
            ),
        ),
        command(
            "block show",
            "block.show",
            _SHOW_BLOCK,
            "block-show-result",
            args=(argument("NAME", "str", "The block, as name@version or name.", required=True),),
        ),
        command(
            "pipeline check",
            "pipeline.check",
            _CHECK,
            "pipeline-check-result",
            args=(_FILE,),
            errors=(3, 4, 5, 7, 8),
        ),
        command(
            "pipeline run",
            "pipeline.run",
            "Check a pipeline file, then run its steps as one run and measure it on the dev "
            "split. Needs a completed `data carve`. Returns when the run is done, with the run id "
            "(run_...) that `eval run` needs. A finished step of an earlier run with the same "
            "inputs and settings is reused.",
            "run-start-result",
            args=(
                _FILE,
                option("--plan-hash", "str", "Refuse unless the plan still has this hash."),
                flag("--background", "Return the run id at once and run the steps in a driver."),
            ),
            mutating=True,
            errors=(3, 4, 5, 7, 8),
        ),
        command(
            "pipeline show",
            "pipeline.show",
            _SHOW_RUN,
            "pipeline-show-result",
            args=(RUN_OPTION,),
        ),
        command(
            "pipeline cancel",
            "pipeline.cancel",
            _CANCEL,
            "pipeline-cancel-result",
            args=(RUN_OPTION,),
            mutating=True,
        ),
    ),
    tools=(
        tool(
            "block_list",
            "block.list",
            "block list",
            "{shape?, accepts?, gives?, project?}",
            "BlockListResult",
            _LIST,
            milestone="M3",
        ),
        tool(
            "block_show",
            "block.show",
            "block show",
            "{name, project?}",
            "BlockShowResult",
            _SHOW_BLOCK,
            milestone="M3",
        ),
        tool(
            "pipeline_check",
            "pipeline.check",
            "pipeline check",
            "{file?, text?, project?}",
            "PipelineCheckResult",
            _CHECK,
            milestone="M3",
        ),
        tool(
            "pipeline_run",
            "pipeline.run",
            "pipeline run",
            "{file?, text?, plan_hash?, background?, project?}",
            "RunStartResult",
            "Run a pipeline as one run: check it, train its models on this machine and freeze "
            "them as one chain. Give file, the path of the pipeline file, or text, the pipeline "
            "itself. With background, the run id comes back at once: see pipeline_show.",
            milestone="M3",
        ),
        tool(
            "pipeline_show",
            "pipeline.show",
            "pipeline show",
            "{run, project?}",
            "PipelineShowResult",
            _SHOW_RUN,
            milestone="M3",
        ),
        tool(
            "pipeline_cancel",
            "pipeline.cancel",
            "pipeline cancel",
            "{run, project?}",
            "PipelineCancelResult",
            _CANCEL,
            milestone="M3",
        ),
    ),
)
