"""What a block must be, as checks (SPEC-015 section 1.9, REQ-015-44).

`plugins` uses the checks of the descriptor and of the output on every installed block, and
`check_block` runs the whole suite on one block with an example of its input.
"""

import re
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Final, cast

from pydantic import ValidationError

from subledger.backends.base import Predictor
from subledger.core.errors import SubledgerError
from subledger.core.ids import canonical_json
from subledger.core.types import JsonValue
from subledger.pipelines.types import (
    BUILTIN_TYPES,
    LINKS,
    MODEL,
    PAIRS,
    PREDICTIONS,
    ROWS,
    SCORES,
    Block,
    BlockDescriptor,
    is_table,
)

__all__ = ["Example", "check_block", "descriptor_fault", "output_fault"]

_NAME: Final = re.compile(r"([a-z][a-z0-9_]*)(\.[a-z][a-z0-9_]*)+")
_PAIR_KEYS: Final = {
    PAIRS: {"first", "second", "features", "first_text", "second_text"},
    SCORES: {"first", "second", "score"},
}


@dataclass(frozen=True)
class Example:
    """One valid step of a block and the input it reads."""

    rows: list[dict[str, JsonValue]]
    config: dict[str, JsonValue] = field(default_factory=dict[str, JsonValue])
    models: Mapping[str, Predictor] = field(default_factory=dict[str, Predictor])
    shape_config: dict[str, JsonValue] = field(default_factory=dict[str, JsonValue])


def descriptor_fault(block: Block) -> str | None:
    """Why the descriptor does not describe a block, else None. The words are fixed."""
    found = block.descriptor
    named = _NAME.fullmatch(found.name)
    if named is None or found.version < 1:
        return "the name or version is not valid"
    own = re.compile(rf"{named[1]}\.[a-z][a-z0-9_]*@[1-9][0-9]*")
    if any(own.fullmatch(kind) is None or not columns for kind, columns in found.types.items()):
        return "a declared type needs the prefix of the block and its columns"
    used = [kind for port in found.inputs.values() for kind in port.accepts]
    if any(
        k not in BUILTIN_TYPES and k not in found.types for k in [*used, *found.outputs.values()]
    ):
        return "a type is neither built in nor declared"
    applies = found.phase == "apply"
    if applies != (block.apply is not None) or (block.apply is None) == (block.run is None):
        return "the phase does not match the function"
    if not found.outputs:
        return "a block has an output"
    return _apply_fault(found) if applies else None


def _apply_fault(found: BlockDescriptor) -> str | None:
    tables = [p for p in found.inputs.values() if all(map(is_table, p.accepts))]
    others = [p for p in found.inputs.values() if p.accepts != [MODEL]]
    if len(found.outputs) != 1 or len(tables) != 1 or others != tables:
        return "an apply block reads one table and models, and writes one table"
    return None


def labels_reach(block: Block) -> bool:
    """True when the executor would leave the labels on what an `apply` block reads."""
    ports = block.descriptor.inputs.values()
    return block.descriptor.phase == "apply" and any(port.use != "apply" for port in ports)


def _number(value: JsonValue) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and 0 <= value <= 1


def _row_fits(row: Mapping[str, JsonValue], kind: str, columns: list[str] | None) -> bool:
    if kind == ROWS:
        return True
    if kind == PREDICTIONS:
        return set(row) == {"label", "confidence"} and (
            isinstance(row["label"], str) and _number(row["confidence"])
        )
    if kind == LINKS:
        return {"links", "confidences"} <= set(row) <= {"links", "confidences", "candidates"}
    if kind in _PAIR_KEYS:
        pairs = row.get("pairs")
        return isinstance(pairs, list) and all(
            isinstance(item, dict)
            and _PAIR_KEYS[kind] <= set(item)
            and (kind != SCORES or _number(item["score"]))
            for item in pairs
        )
    return columns is not None and set(row) == set(columns)


def output_fault(block: Block, n_inputs: int, outputs: object) -> bool:
    """True when what an apply block returned does not fit the type of its output port."""
    [kind] = block.descriptor.outputs.values()
    columns = block.descriptor.types.get(kind)
    if not isinstance(outputs, list):
        return True
    rows: list[object] = list(outputs)  # pyright: ignore[reportUnknownArgumentType] - any list
    if len(rows) != n_inputs:
        return True
    try:
        canonical_json(cast("JsonValue", rows))
        return not all(
            isinstance(row, dict) and _row_fits(row, kind, columns)  # pyright: ignore[reportUnknownArgumentType] - checked by canonical_json
            for row in rows
        )
    except (TypeError, ValueError, SubledgerError):
        return True


def _refuses_unknown_keys(block: Block, config: Mapping[str, JsonValue]) -> bool:
    try:
        block.descriptor.config_model.model_validate({**config, "unknown_key_probe": 1})
    except ValidationError:
        return True
    return False


def _applied(block: Block, example: Example) -> list[dict[str, JsonValue]]:
    assert block.apply is not None  # noqa: S101 - the caller has an apply block
    config = block.descriptor.config_model.model_validate(example.config)
    if block.bind is not None:
        config = block.bind(config, example.shape_config)
    return block.apply(config, example.models, deepcopy(example.rows))


def check_block(block: Block, example: Example) -> list[str]:
    """The names of the checks that `block` fails: empty for a block that conforms.

    The checks are `descriptor`, `config`, `no_label`, `example`, `deterministic` and
    `output_type`. The last three run the function of an apply block.
    """
    failed: list[str] = []
    if descriptor_fault(block) is not None:
        failed.append("descriptor")
    if not _refuses_unknown_keys(block, example.config):
        failed.append("config")
    if labels_reach(block):
        failed.append("no_label")
    try:
        block.descriptor.config_model.model_validate(example.config)
        if block.apply is None:
            return failed
        first = _applied(block, example)
        second = _applied(block, example)
    except Exception:  # noqa: BLE001 - any fault of the block fails the example step
        return [*failed, "example"]
    if "descriptor" in failed:
        return failed
    if output_fault(block, len(example.rows), first):
        failed.append("output_type")
    elif canonical_json([*first]) != canonical_json([*second]):
        failed.append("deterministic")
    return failed
