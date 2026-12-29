"""Read a pipeline file and check it as a whole, before anything trains (SPEC-015 1.1 and 1.3).

Every fault is collected. A message holds the rule, a JSON pointer and fixed words: never a
config value. A key or name of the file that is not a plain identifier shows as `*`.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from typing import Final

import yaml
from pydantic import BaseModel, ValidationError

from subledger.core.errors import DEFAULT_HINTS, ErrorCode, ErrorItem, OpFailure
from subledger.core.ids import canonical_json, content_id
from subledger.core.types import JsonValue
from subledger.pipelines.types import (
    CHAIN,
    COMPARATORS,
    MODEL,
    MODELS,
    PREDICTIONS,
    TABLE_TYPES,
    THRESHOLD,
    Block,
    Split,
)
from subledger.shapes.enums import Shape
from subledger.taskspec.yamlread import read_yaml

__all__ = ["CheckedStep", "Document", "Pipeline", "check_pipeline", "read_document"]

_STEP_NAME: Final = re.compile(r"[a-z][a-z0-9_]{0,31}")
_PIPELINE_NAME: Final = re.compile(r"[a-z][a-z0-9_-]{0,62}")
_SEGMENT: Final = re.compile(r"[A-Za-z0-9_.@-]{1,64}")
_TASK_KEYS: Final = frozenset({"gate", "metric", "privacy", "limits", "split", "checks"})
_TOP_KEYS: Final = frozenset({"pipeline_version", "name", "task", "seed", "steps"})
_STEP_KEYS: Final = frozenset({"uses", "in", "config"})
# A training step leaves its model in `artifacts/<step>`, so it cannot take these folder names.
_RESERVED: Final = frozenset({*COMPARATORS, "tfidf_logreg", "chain"})
_DEFAULT_SEED: Final = 1337


@dataclass(frozen=True, slots=True)
class CheckedStep:
    name: str
    block: Block
    config: BaseModel
    inputs: Mapping[str, tuple[str, str]]  # port to (step, output port)


@dataclass(frozen=True, slots=True)
class Pipeline:
    name: str
    task: str
    seed: int
    steps: tuple[CheckedStep, ...]  # in run order
    pipeline_hash: str
    canonical: dict[str, JsonValue]


class _Faults:
    def __init__(self) -> None:
        self.items: list[ErrorItem] = []

    def add(self, rule: str, path: tuple[object, ...], text: str) -> None:
        pointer = "/" + "/".join(
            str(part) if _SEGMENT.fullmatch(str(part)) else "*" for part in path
        )
        self.items.append(
            ErrorItem(
                code=ErrorCode.E_PIPELINE_INVALID,
                message=f"{rule} {pointer}: {text}",
                hint=DEFAULT_HINTS[ErrorCode.E_PIPELINE_INVALID],
            )
        )

    def keys(self, mapping: Mapping[object, object], allowed: frozenset[str], *at: object) -> None:
        for key in mapping:
            if key in allowed:
                continue
            if key in _TASK_KEYS:
                self.add("V12", (*at, key), "this key belongs to the task file.")
            else:
                self.add("V1", (*at, key), "this key does not exist.")

    def stop(self) -> None:
        if self.items:
            raise OpFailure(self.items)


@dataclass(frozen=True, slots=True)
class Document:
    """The parsed file, and the faults that reading it found."""

    content: Mapping[object, object]
    duplicates: tuple[str, ...]

    @property
    def task(self) -> str | None:
        task = self.content.get("task")
        return task if isinstance(task, str) else None


def _mapping(value: object) -> Mapping[object, object] | None:
    if not isinstance(value, dict):
        return None
    found: dict[object, object] = dict(value.items())  # pyright: ignore[reportUnknownArgumentType] - YAML is untyped
    return found


def read_document(data: bytes) -> Document:
    """Parse the YAML with the task loader's reader. `E_PIPELINE_INVALID` if it cannot be read."""
    faults = _Faults()
    try:
        value, duplicates = read_yaml(data.decode("utf-8-sig"))
    except (ValueError, RecursionError, yaml.YAMLError):
        value, duplicates = None, []
    content = _mapping(value)
    if content is None:
        faults.add("V1", (), "the file is not a readable YAML mapping without aliases.")
        faults.stop()
    assert content is not None  # noqa: S101 - `stop` raised otherwise
    return Document(content, tuple(duplicates))


@dataclass(slots=True)
class _Draft:
    """One step while it is being checked."""

    name: str
    block: Block | None
    config: BaseModel | None
    refs: dict[str, tuple[str, str]]  # well-formed input references
    wired: set[str]  # ports named under `in`


def _header(document: Document, faults: _Faults) -> tuple[str, str, int]:
    content = document.content
    for pointer in document.duplicates:
        faults.add("V1", tuple(pointer.split("/")[1:]), "this key is repeated.")
    faults.keys(content, _TOP_KEYS)
    version = content.get("pipeline_version")
    if type(version) is not int or version != 1:
        faults.add("V1", ("pipeline_version",), "the version must be 1.")
    name = content.get("name")
    if not isinstance(name, str) or _PIPELINE_NAME.fullmatch(name) is None:
        faults.add("V1", ("name",), "a name of lower-case letters, digits, _ or - is required.")
        name = ""
    if document.task is None:
        faults.add("V1", ("task",), "the task name is required.")
    seed = content.get("seed", _DEFAULT_SEED)
    if type(seed) is not int or not 0 <= seed < 2**31:
        faults.add("V1", ("seed",), "the seed must be a whole number from 0.")
        seed = _DEFAULT_SEED
    return name, document.task or "", seed


def _config(
    block: Block, value: object, faults: _Faults, at: tuple[object, ...]
) -> BaseModel | None:
    mapping = _mapping(value)
    if mapping is None:
        faults.add("V1", at, "the config must be a mapping.")
        return None
    model = block.descriptor.config_model
    foreign = {key for key in mapping if key in _TASK_KEYS and key not in model.model_fields}
    for key in sorted(map(str, foreign)):
        faults.add("V12", (*at, key), "this key belongs to the task file.")
    try:
        return model.model_validate({k: v for k, v in mapping.items() if k not in foreign})
    except ValidationError as err:
        for error in err.errors(include_input=False, include_context=False):
            faults.add("V1", (*at, *error["loc"]), f"invalid config value ({error['type']}).")
        return None


def _step(name: str, value: object, blocks: Mapping[str, Block], faults: _Faults) -> _Draft:
    at: tuple[object, ...] = ("steps", name)
    draft = _Draft(name, None, None, {}, set())
    body = _mapping(value)
    if body is None:
        faults.add("V1", at, "a step must be a mapping.")
        return draft
    faults.keys(body, _STEP_KEYS, *at)
    uses = body.get("uses")
    draft.block = blocks.get(uses) if isinstance(uses, str) else None
    if draft.block is None:
        faults.add("V1", (*at, "uses"), "no block has this name and version.")
    else:
        draft.config = _config(draft.block, body.get("config", {}), faults, (*at, "config"))
    wiring = _mapping(body.get("in", {}))
    if wiring is None:
        faults.add("V1", (*at, "in"), "`in` must be a mapping.")
        return draft
    for port, ref in wiring.items():
        draft.wired.add(str(port))
        parts = ref.split(".") if isinstance(ref, str) else []
        if len(parts) != 2:  # noqa: PLR2004 - "<step>.<output port>"
            faults.add("V1", (*at, "in", port), "an input is <step>.<output port>.")
            continue
        draft.refs[str(port)] = (parts[0], parts[1])
    return draft


def _wiring(draft: _Draft, drafts: Mapping[str, _Draft], shape: Shape, faults: _Faults) -> None:
    """Rules V1 (ports exist), V2 (types and required ports) and V4 (shape)."""
    block = draft.block
    if block is None:
        return
    at = ("steps", draft.name)
    if shape not in block.descriptor.shapes:
        faults.add("V4", (*at, "uses"), "the block does not support the shape of the task.")
    for port in sorted(draft.wired - set(block.descriptor.inputs)):
        faults.add("V1", (*at, "in", port), "the block has no such input port.")
    for port, spec in block.descriptor.inputs.items():
        if port not in draft.wired:
            if spec.required:
                faults.add("V2", (*at, "in", port), "this required port is empty.")
            continue
        if port not in draft.refs:
            continue
        step, output = draft.refs[port]
        source = drafts.get(step)
        if source is None:
            faults.add("V1", (*at, "in", port), "no step has this name.")
        elif source.block is not None:
            kind = source.block.descriptor.outputs.get(output)
            if kind is None:
                faults.add("V1", (*at, "in", port), "that step has no such output port.")
            elif kind not in spec.accepts:
                faults.add("V2", (*at, "in", port), "the port does not accept this type.")


def _order(drafts: Mapping[str, _Draft], faults: _Faults) -> list[str]:
    """The run order: ties keep the order of the file. Empty when there is a cycle."""
    position = {name: index for index, name in enumerate(drafts)}
    sorter: TopologicalSorter[str] = TopologicalSorter(
        {
            name: sorted({step for step, _ in draft.refs.values() if step in drafts})
            for name, draft in drafts.items()
        }
    )
    try:
        sorter.prepare()
    except CycleError:
        faults.add("V3", ("steps",), "the steps form a cycle.")
        return []
    order: list[str] = []
    while sorter.is_active():
        for name in sorted(sorter.get_ready(), key=position.__getitem__):
            order.append(name)
            sorter.done(name)
    return order


def _outputs_used(drafts: Mapping[str, _Draft], faults: _Faults) -> None:
    used = {ref for draft in drafts.values() for ref in draft.refs.values()}
    for name, draft in drafts.items():
        if draft.block is None:
            continue
        for port, kind in draft.block.descriptor.outputs.items():
            if kind != CHAIN and (name, port) not in used:
                faults.add("V3", ("steps", name), f"the output {port} is never used.")


def _roles(order: list[str], drafts: Mapping[str, _Draft], faults: _Faults) -> None:
    """Rule V5: follow which splits each table holds, and what a port would be left with."""
    wanted: dict[str, frozenset[Split]] = {
        "fit": frozenset({"train"}),
        "tune": frozenset({"dev"}),
        "apply": frozenset({"train", "dev"}),
    }
    holds: dict[tuple[str, str], frozenset[Split]] = {}
    sources = 0
    for name in order:
        draft = drafts[name]
        if draft.block is None:
            continue
        descriptor = draft.block.descriptor
        seen: set[Split] = set()
        tables = False
        for port, spec in descriptor.inputs.items():
            ref = draft.refs.get(port)
            if ref is None or ref not in holds:
                continue
            tables = True
            given = holds[ref] & wanted[spec.use]
            if not given:
                text = "this port would get none of the rows it is for."
                faults.add("V5", ("steps", name, "in", port), text)
            seen |= given
        if descriptor.phase == "source":
            sources += 1
            if sources > 1:  # a run has one train file and one dev file
                faults.add("V5", ("steps", name), "a pipeline has one source of rows.")
        for port, kind in descriptor.outputs.items():
            if kind in TABLE_TYPES:
                holds[name, port] = frozenset(seen) if tables else wanted["apply"]


def _result(drafts: Mapping[str, _Draft], faults: _Faults) -> None:
    """Rule V8: one chain, with its comparators and a threshold fitted on what it freezes."""
    chains = [
        draft
        for draft in drafts.values()
        if draft.block is not None and CHAIN in draft.block.descriptor.outputs.values()
    ]
    if len(chains) != 1:
        faults.add("V8", ("steps",), "a pipeline ends in exactly one chain.")
        return
    [chain] = chains
    assert chain.block is not None  # noqa: S101 - filtered above
    ports = chain.block.descriptor.inputs
    if not any(MODELS in spec.accepts and port in chain.wired for port, spec in ports.items()):
        text = "the comparators of the shape are missing."
        faults.add("V8", ("steps", chain.name, "in", "baselines"), text)
    _threshold_source(chain, drafts, faults)


def _refs(draft: _Draft, kind: str) -> set[tuple[str, str]]:
    """What is wired to the input ports of `draft` that accept `kind`."""
    assert draft.block is not None  # noqa: S101 - the caller has a block
    ports = draft.block.descriptor.inputs
    return {
        ref for port, ref in draft.refs.items() if port in ports and kind in ports[port].accepts
    }


def _kind(ref: tuple[str, str], drafts: Mapping[str, _Draft]) -> str | None:
    source = drafts.get(ref[0])
    if source is None or source.block is None:
        return None
    return source.block.descriptor.outputs.get(ref[1])


def _miswired(draft: _Draft, drafts: Mapping[str, _Draft]) -> bool:
    """True when a predictions port of `draft` already has a fault of its own (V1 or V2)."""
    assert draft.block is not None  # noqa: S101 - the caller has a block
    for port, spec in draft.block.descriptor.inputs.items():
        if PREDICTIONS not in spec.accepts:
            continue
        if port not in draft.wired:
            if spec.required:
                return True
        elif port not in draft.refs or _kind(draft.refs[port], drafts) not in spec.accepts:
            return True
    return False


def _threshold_source(chain: _Draft, drafts: Mapping[str, _Draft], faults: _Faults) -> None:
    """A threshold fitted on other predictions says nothing about the frozen ones."""
    assert chain.block is not None  # noqa: S101 - the caller has a block
    frozen = {ref for ref in _refs(chain, PREDICTIONS) if _kind(ref, drafts) == PREDICTIONS}
    if not frozen:  # an empty or wrong output port is rule V2
        return
    for port, ref in chain.refs.items():
        spec = chain.block.descriptor.inputs.get(port)
        source = drafts.get(ref[0])
        if spec is None or THRESHOLD not in spec.accepts or source is None or source.block is None:
            continue
        if not _miswired(source, drafts) and not frozen & _refs(source, PREDICTIONS):
            text = "this threshold was not fitted on the output that the chain freezes."
            faults.add("V8", ("steps", chain.name, "in", port), text)


def check_pipeline(
    document: Document, shape: Shape | None, blocks: Mapping[str, Block]
) -> Pipeline:
    """Return the checked pipeline, else raise `OpFailure` with one item for each fault.

    `shape` is None when the file names no task: only the file itself is then checked.
    """
    faults = _Faults()
    name, task, seed = _header(document, faults)
    steps = _mapping(document.content.get("steps"))
    if not steps:
        faults.add("V1", ("steps",), "at least one step is required.")
        faults.stop()
    assert steps is not None  # noqa: S101 - `stop` raised otherwise
    drafts: dict[str, _Draft] = {}
    for key, value in steps.items():
        if not isinstance(key, str) or _STEP_NAME.fullmatch(key) is None:
            faults.add("V1", ("steps", key), "a step name matches ^[a-z][a-z0-9_]{0,31}$.")
            continue
        drafts[key] = _step(key, value, blocks, faults)
        block = drafts[key].block
        if block is not None and key in _RESERVED and MODEL in block.descriptor.outputs.values():
            faults.add("V1", ("steps", key), "this step name is reserved for a run folder.")
    if shape is None:
        faults.stop()
    assert shape is not None  # noqa: S101 - a file with no task has a fault
    for draft in drafts.values():
        _wiring(draft, drafts, shape, faults)
    order = _order(drafts, faults)
    _roles(order, drafts, faults)
    if all(draft.block is not None for draft in drafts.values()) and len(drafts) == len(steps):
        _outputs_used(drafts, faults)
        _result(drafts, faults)
    faults.stop()
    return _pipeline(name, task, seed, [drafts[step] for step in order])


def _pipeline(name: str, task: str, seed: int, drafts: list[_Draft]) -> Pipeline:
    steps: list[CheckedStep] = []
    canonical_steps: dict[str, JsonValue] = {}
    for draft in drafts:
        assert draft.block is not None  # noqa: S101 - no fault
        assert draft.config is not None  # noqa: S101 - no fault
        steps.append(CheckedStep(draft.name, draft.block, draft.config, draft.refs))
        descriptor = draft.block.descriptor
        canonical_steps[draft.name] = {
            "uses": f"{descriptor.name}@{descriptor.version}",
            "in": {port: f"{step}.{output}" for port, (step, output) in draft.refs.items()},
            "config": draft.config.model_dump(mode="json", exclude_none=True),
        }
    canonical: dict[str, JsonValue] = {
        "pipeline_version": 1,
        "name": name,
        "task": task,
        "seed": seed,
        "steps": canonical_steps,
    }
    canonical_json(canonical)  # refuses a value that cannot be hashed
    return Pipeline(name, task, seed, tuple(steps), content_id("pl", canonical), canonical)
