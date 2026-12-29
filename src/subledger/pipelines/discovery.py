"""What an agent needs to write a pipeline file, from the descriptors of the blocks alone."""

from collections.abc import Mapping
from typing import Final

from subledger.core.types import JsonValue
from subledger.pipelines.reports import (
    BlockLine,
    BlockPort,
    BlockShowResult,
    PipelineFile,
)
from subledger.pipelines.types import MODEL, Block
from subledger.shapes.enums import Shape

__all__ = ["PIPELINE_FILE", "block_line", "block_list", "block_show", "example_step"]

PIPELINE_FILE: Final = PipelineFile(
    example={
        "pipeline_version": 1,
        "name": "my-pipeline",
        "task": "<the task name>",
        "seed": 1337,
        "steps": {},
    },
    steps=(
        "<step name>: {uses: <block>@<version>, in: {<input port>: <step>.<output port>}, "
        "config: {...}}. A step name matches ^[a-z][a-z0-9_]{0,31}$. `in` and `config` may be "
        "left out when empty."
    ),
    result=(
        "Exactly one chain.freeze step. Its output port takes predictions (links for a Match "
        "task), its threshold port a threshold fitted on that output and its baselines port the "
        "comparators. Every other output is used. No key of the task file."
    ),
)


def block_line(block: Block) -> BlockLine:
    descriptor = block.descriptor
    return BlockLine(
        name=descriptor.name,
        version=descriptor.version,
        uses=f"{descriptor.name}@{descriptor.version}",
        summary=descriptor.summary,
        inputs={
            port: BlockPort(accepts=list(spec.accepts), use=spec.use, required=spec.required)
            for port, spec in descriptor.inputs.items()
        },
        outputs=dict(descriptor.outputs),
    )


def block_list(
    blocks: Mapping[str, Block],
    *,
    shape: Shape | None = None,
    accepts: str | None = None,
    gives: str | None = None,
) -> list[BlockLine]:
    return [
        block_line(block)
        for block in blocks.values()
        if (shape is None or shape in block.descriptor.shapes)
        and (accepts is None or any(accepts in p.accepts for p in block.descriptor.inputs.values()))
        and (gives is None or gives in block.descriptor.outputs.values())
    ]


def _value(schema: Mapping[str, JsonValue]) -> JsonValue:
    """One value that a JSON Schema of a config field allows."""
    if "default" in schema and schema["default"] is not None:
        return schema["default"]
    choices = schema.get("enum")
    if isinstance(choices, list) and choices:
        return choices[0]
    kind = schema.get("type")
    if kind == "array":
        items = schema.get("items")
        return [_value(items if isinstance(items, dict) else {})]
    if kind == "integer":
        low = schema.get("minimum")
        return low if isinstance(low, int) else 1
    if kind == "boolean":
        return False
    pattern = str(schema.get("pattern", ""))
    # A dataset id and a run id are the patterned strings of the built-in blocks.
    prefix = next((p for p in ("ds_", "run_") if pattern.startswith(f"^{p}")), None)
    return "value" if prefix is None else f"{prefix}0123456789abcdef"


def example_step(block: Block) -> dict[str, JsonValue]:
    """A step of the block: each port wired to a step named after what it takes.

    The config holds the required fields only, so every other setting keeps its default.
    """
    descriptor = block.descriptor
    wiring: dict[str, JsonValue] = {}
    for port, spec in descriptor.inputs.items():
        kind = spec.accepts[0].split("@")[0]
        wiring[port] = f"{kind}.{kind}"
    schema = descriptor.config_model.model_json_schema()
    properties = schema.get("properties", {})
    config: dict[str, JsonValue] = {
        field: _value(properties[field]) for field in schema.get("required", [])
    }
    step: dict[str, JsonValue] = {"uses": f"{descriptor.name}@{descriptor.version}"}
    if wiring:
        step["in"] = wiring
    if config:
        step["config"] = config
    return step


def _example_name(block: Block, step: Mapping[str, JsonValue]) -> str:
    """A step name the checker accepts, which is not also a step that the example reads."""
    descriptor = block.descriptor
    if MODEL in descriptor.outputs.values():
        return "model"  # its method name is a run folder, so V1 reserves it
    name = descriptor.name.split(".")[-1]
    wiring = step.get("in")
    sources: list[JsonValue] = list(wiring.values()) if isinstance(wiring, dict) else []
    read = [str(source).split(".")[0] for source in sources]
    return descriptor.name.replace(".", "_") if name in read else name


def block_show(block: Block) -> BlockShowResult:
    descriptor = block.descriptor
    step = example_step(block)
    return BlockShowResult(
        **block_line(block).model_dump(),
        shapes=[shape.value for shape in descriptor.shapes],
        phase=descriptor.phase,
        runs_as=descriptor.runs_as,
        determinism=descriptor.determinism,
        whole_batch=descriptor.whole_batch,
        source=descriptor.source,
        data_leaves_machine=descriptor.data_leaves_machine,
        config_schema=descriptor.config_model.model_json_schema(),
        example={_example_name(block, step): step},
        file=PIPELINE_FILE,
    )
