"""What a block must be, as checks (SPEC-015 section 1.9, REQ-015-44).

`plugins` uses the checks of the descriptor and of the output on every installed block, and
`check_block` runs the whole suite on one block with an example of its input.
"""

import re
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, cast

from pydantic import ValidationError

from subledger.backends.base import Predictor
from subledger.core.errors import SubledgerError
from subledger.core.ids import canonical_json
from subledger.core.types import JsonValue
from subledger.pipelines.types import (
    BUILTIN_TYPES,
    CHAIN,
    LABELLED_ROWS,
    LINKS,
    MODEL,
    MODELS,
    PAIRS,
    PREDICTIONS,
    ROWS,
    SCORES,
    THRESHOLD,
    Block,
    BlockDescriptor,
    ModelSet,
    ModelValue,
    Table,
    ThresholdValue,
    is_table,
)

__all__ = [
    "BUILTIN_PREFIXES",
    "Example",
    "block_faults",
    "check_block",
    "descriptor_fault",
    "labels_reach",
    "output_fault",
    "run_fault",
]

_NAME: Final = re.compile(r"([a-z][a-z0-9_]*)(\.[a-z][a-z0-9_]*)+")
# The prefixes of the blocks that ship. A test compares this with the registry.
_TWO: Final = 2  # record ids of one link
BUILTIN_PREFIXES: Final = frozenset(
    {"rows", "train", "apply", "fit", "chain", "pairs", "score", "assign", "model"}
)
_CHECKS: Final = (
    "descriptor",
    "config",
    "no_label",
    "example",
    "deterministic",
    "output_type",
    "not_run",
)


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
    if any(
        own.fullmatch(kind) is None
        or not all(columns)
        or len({*columns}) != len(columns)
        or not columns
        for kind, columns in found.types.items()
    ):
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


def block_faults(block: Block) -> list[tuple[str, str]]:
    """What keeps `block` from being registered, as (check, fixed words). Every installed
    package's block passes these, and so does `check_block`."""
    found = block.descriptor
    faults: list[tuple[str, str]] = []
    fault = descriptor_fault(block)
    if fault is not None:
        faults.append(("descriptor", fault))
    if found.config_model.model_config.get("extra") != "forbid":
        faults.append(("config", "its config takes unknown keys"))
    if found.runs_as != "inline":
        faults.append(("descriptor", "a plugin block runs inline"))
    # A source would choose the rows and a freeze block would write the chain itself.
    if found.phase not in ("fit", "apply") or CHAIN in found.outputs.values():
        faults.append(("descriptor", "a plugin block is a fit or an apply block"))
    if labels_reach(block):
        faults.append(("no_label", "an apply block may not receive labels"))
    return faults


def _ships(block: Block) -> bool:
    function = block.apply if block.run is None else block.run
    return str(getattr(function, "__module__", "")).startswith("subledger.pipelines.builtin.")


def _number(value: JsonValue) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and 0 <= value <= 1


def _texts(item: Mapping[str, JsonValue], *keys: str) -> bool:
    return all(isinstance(item.get(key), str) for key in keys)


def _id_pairs(value: JsonValue) -> bool:
    return isinstance(value, list) and all(
        isinstance(ids, list) and len(ids) == _TWO and all(isinstance(i, str) for i in ids)
        for ids in value
    )


def _links_fit(row: Mapping[str, JsonValue]) -> bool:
    if not {"links", "confidences"} <= set(row) <= {"links", "confidences", "candidates"}:
        return False
    links, confidences = row["links"], row["confidences"]
    candidates = row.get("candidates")
    return (
        isinstance(links, list)
        and isinstance(confidences, list)
        and len(links) == len(confidences)
        and _id_pairs(links)
        and all(map(_number, confidences))
        and (candidates is None or _id_pairs(candidates))
    )


def _pair_fits(item: JsonValue, kind: str) -> bool:
    if not isinstance(item, dict) or not isinstance(item.get("held"), bool):
        return False
    if kind == SCORES:
        return _texts(item, "first", "second") and _number(item.get("score"))
    return (
        _texts(item, "first", "second", "first_text", "second_text")
        and isinstance(item.get("first_is_out"), bool)
        and isinstance(item.get("features"), dict)
    )


def _prediction_fits(item: JsonValue) -> bool:
    return (
        isinstance(item, dict)
        and set(item) == {"label", "confidence"}
        and isinstance(item["label"], str)
        and _number(item["confidence"])
    )


def _labelled_fits(row: Mapping[str, JsonValue]) -> bool:
    """A case with one prediction for each of its records."""
    records, predicted = row.get("records"), row.get("predicted")
    if not isinstance(records, list) or not isinstance(predicted, dict):
        return False
    ids = [item.get("record_id") for item in records if isinstance(item, dict)]
    return (
        len(ids) == len(records) == len(predicted)
        and set(ids) == set(predicted)
        and all(map(_prediction_fits, predicted.values()))
    )


def _pairs_fit(row: Mapping[str, JsonValue], kind: str) -> bool:
    pairs = row.get("pairs")
    if kind == PAIRS and type(row.get("window_days")) is not int:
        return False
    return isinstance(pairs, list) and all(_pair_fits(item, kind) for item in pairs)


def _row_fits(row: Mapping[str, JsonValue], kind: str, columns: list[str] | None) -> bool:
    if kind == ROWS:
        return True
    if kind == PREDICTIONS:
        return _prediction_fits(dict(row))
    if kind == LABELLED_ROWS:
        return _labelled_fits(row)
    if kind == LINKS:
        return _links_fit(row)
    if kind in (PAIRS, SCORES):
        return _pairs_fit(row, kind)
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


_ARTIFACT: Final = re.compile(r"[A-Za-z0-9_-]+")


def _model_fits(value: object, root: Path) -> bool:
    """A model names a folder of its own, in the run."""
    return (
        isinstance(value, ModelValue)
        and _ARTIFACT.fullmatch(value.name) is not None
        and value.directory.resolve().is_relative_to(root.resolve())
    )


def _value_fits(value: object, kind: str, columns: list[str] | None, root: Path) -> bool:  # noqa: PLR0911 - one branch for each kind of port
    if kind == MODEL:
        return _model_fits(value, root)
    if kind == MODELS:
        return isinstance(value, ModelSet) and all(_model_fits(m, root) for m in value.models)
    if kind == THRESHOLD:
        return isinstance(value, ThresholdValue)
    if not isinstance(value, Table):
        return False
    for record in value.records:
        canonical_json(dict(record.values))
        row_id, label = cast("object", record.row_id), cast("object", record.label)
        if not isinstance(row_id, str) or not isinstance(label, str | None):
            return False
        if columns is not None and set(record.values) != set(columns):
            return False
    return True


def run_fault(block: Block, root: Path, outputs: object) -> bool:
    """True when what a `run` block returned does not fit its output ports."""
    ports = block.descriptor.outputs
    if not isinstance(outputs, dict):
        return True
    found = cast("dict[str, object]", outputs)
    if set(found) != set(ports):
        return True
    try:
        return not all(
            _value_fits(found[port], kind, block.descriptor.types.get(kind), root)
            for port, kind in ports.items()
        )
    except (AttributeError, TypeError, ValueError, OSError, SubledgerError):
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
    table = deepcopy(example.rows)
    outputs = block.apply(config, example.models, table)
    if not example.rows or canonical_json([*table]) != canonical_json([*example.rows]):
        msg = "an example has rows, and a block does not change its input"
        raise ValueError(msg)
    return outputs


def _static_faults(block: Block, example: Example) -> set[str]:
    failed: set[str] = set()
    try:
        failed.update(check for check, _words in block_faults(block))
        prefix = block.descriptor.name.split(".")[0]
        if prefix in BUILTIN_PREFIXES and not _ships(block):
            failed.add("descriptor")
    except (Exception, SystemExit):  # noqa: BLE001 - a block that cannot be read
        failed.add("descriptor")
    try:
        if not _refuses_unknown_keys(block, example.config):
            failed.add("config")
    except (Exception, SystemExit):  # noqa: BLE001 - a validator of the block raised
        failed.add("config")
    return failed


def check_block(block: Block, example: Example) -> list[str]:
    """The names of the checks that `block` fails: empty for a block that conforms.

    The checks are `descriptor`, `config`, `no_label`, `example`, `deterministic`,
    `output_type` and `not_run`. A `fit` block is not run here: it gets `not_run`, so that an
    empty result always means that the example ran.
    """
    failed = _static_faults(block, example)
    try:
        block.descriptor.config_model.model_validate(example.config)
        if block.apply is None:
            failed.add("not_run")
        else:
            first = _applied(block, example)
            second = _applied(block, example)
            if "descriptor" not in failed:
                if output_fault(block, len(example.rows), first):
                    failed.add("output_type")
                elif canonical_json([*first]) != canonical_json([*second]):
                    failed.add("deterministic")
    except (Exception, SystemExit):  # noqa: BLE001 - any fault of the block fails the example
        failed.add("example")
    return [check for check in _CHECKS if check in failed]
