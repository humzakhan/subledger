"""What `block list`, `block show` and `pipeline show` return (SPEC-015 section 1.6)."""

from pydantic import BaseModel

from subledger.core.types import JsonValue

__all__ = [
    "BlockLine",
    "BlockListResult",
    "BlockPort",
    "BlockShowResult",
    "PipelineFile",
    "PipelineShowResult",
    "StepState",
]


class BlockPort(BaseModel):
    accepts: list[str]
    use: str  # "fit": train rows, "tune": dev rows, "apply": both without labels
    required: bool


class PipelineFile(BaseModel):
    """How to write a pipeline file (SPEC-015 section 1.1)."""

    example: dict[str, JsonValue]  # the top-level keys, with `steps` empty
    steps: str  # what one entry of `steps` holds
    result: str  # what a whole file must hold


class BlockLine(BaseModel):
    name: str
    version: int
    uses: str  # what a step writes: "name@version"
    summary: str
    inputs: dict[str, BlockPort]
    outputs: dict[str, str]  # port name to type


class BlockListResult(BaseModel):
    blocks: list[BlockLine]
    file: PipelineFile


class BlockShowResult(BlockLine):
    shapes: list[str]
    phase: str
    runs_as: str
    determinism: str
    whole_batch: bool
    source: str
    data_leaves_machine: bool
    config_schema: dict[str, JsonValue]
    example: dict[str, JsonValue]  # one step, under its name
    file: PipelineFile


class StepState(BaseModel):
    step: str
    uses: str
    state: str  # "queued", "running", "done", "failed", "cancelled", "lost" or "not_run"
    reused: bool
    reused_from: str | None  # the run the outputs were copied from
    outputs: dict[str, JsonValue]  # port name to file hash
    privacy_class: str | None
    evidence: str | None


class PipelineShowResult(BaseModel):
    run_id: str
    task: str
    pipeline_hash: str
    steps: list[StepState]  # in run order
