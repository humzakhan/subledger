"""Read a pipeline file and check it as a whole, before anything trains (SPEC-015 1.1 and 1.3).

Every fault is collected, each with what is needed to repair it (see `faults`).
"""

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from typing import Final

import yaml
from pydantic import BaseModel, ValidationError

from subledger.core.ids import canonical_json, content_id
from subledger.core.types import JsonValue
from subledger.pipelines.builtin.train import TRAIN_METHODS
from subledger.pipelines.faults import Faults, kind_of
from subledger.pipelines.rules import Node, check_fitted_rows, check_served_steps
from subledger.pipelines.types import (
    CHAIN,
    COMPARATORS,
    LINKS,
    MATCH_COMPARATORS,
    MODEL,
    MODELS,
    PREDICTIONS,
    THRESHOLD,
    Block,
    Split,
    is_table,
)
from subledger.shapes.enums import Shape
from subledger.taskspec.yamlread import read_yaml

__all__ = [
    "CheckedStep",
    "Document",
    "LimitCheck",
    "Pipeline",
    "check_pipeline",
    "read_document",
]

_STEP_NAME: Final = re.compile(r"[a-z][a-z0-9_]{0,31}")
_PIPELINE_NAME: Final = re.compile(r"[a-z][a-z0-9_-]{0,62}")
_TASK_KEYS: Final = frozenset({"gate", "metric", "privacy", "limits", "split", "checks"})
_TOP_KEYS: Final = frozenset({"pipeline_version", "name", "task", "seed", "steps"})
_STEP_KEYS: Final = frozenset({"uses", "in", "config"})
# A step that gives a model leaves it in `artifacts/<step>`. These folders are written by others:
# the comparators, the folder each job fetches into, and the chain. They are also the scored rungs.
_RESERVED: Final = frozenset({*COMPARATORS, *MATCH_COMPARATORS, *TRAIN_METHODS, "chain"})
_ANSWERS: Final = (PREDICTIONS, LINKS)  # what a chain answers with: a Classify or a Match table
_DEFAULT_SEED: Final = 1337
# A step name becomes a folder, and Windows keeps these names for devices. Refused everywhere,
# so that a file that passes on one platform runs on the others.
_DEVICE_NAMES: Final = frozenset(
    {"con", "prn", "aux", "nul", *(f"{stem}{n}" for stem in ("com", "lpt") for n in range(1, 10))}
)


@dataclass(frozen=True, slots=True)
class CheckedStep:
    name: str
    block: Block
    config: BaseModel
    inputs: Mapping[str, tuple[str, str]]  # port to (step, output port)


# Rules V9 to V11, which need the task and this machine: the block of each step that has a known
# one, and the steps whose config is valid too.
type LimitCheck = Callable[[Mapping[str, Block], Sequence[CheckedStep], Faults], None]


@dataclass(frozen=True, slots=True)
class Pipeline:
    name: str
    task: str
    seed: int
    steps: tuple[CheckedStep, ...]  # in run order
    pipeline_hash: str
    canonical: dict[str, JsonValue]


def _keys(
    faults: Faults, mapping: Mapping[object, object], allowed: frozenset[str], *at: object
) -> None:
    for key in mapping:
        if key in allowed:
            continue
        rule, text, actual = "V1", "this key does not exist.", "unknown key"
        if key in _TASK_KEYS:
            rule, text, actual = "V12", "this key belongs to the task file.", "task file key"
        faults.add(
            rule, (*at, key), text, expected="known key", actual=actual, choices=sorted(allowed)
        )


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


def _has_merge_key(text: str) -> bool:
    """A `<<` merge would let a later key replace an earlier one without a word.

    Call only after `read_yaml`: it has refused aliases, so no node is visited twice.
    """
    root = yaml.compose(text, Loader=yaml.SafeLoader)
    nodes: list[yaml.Node] = [] if root is None else [root]
    while nodes:
        node = nodes.pop()
        if isinstance(node, yaml.MappingNode):
            for key, value in node.value:
                if key.tag == "tag:yaml.org,2002:merge":
                    return True
                nodes += [key, value]
        elif isinstance(node, yaml.SequenceNode):
            nodes += node.value
    return False


def read_document(data: bytes) -> Document:
    """Parse the YAML with the task loader's reader. `E_PIPELINE_INVALID` if it cannot be read."""
    faults = Faults()
    merged = False
    try:
        text = data.decode("utf-8-sig")
        value, duplicates = read_yaml(text)
        merged = _has_merge_key(text)
    except (
        yaml.YAMLError,
        ValueError,
        RecursionError,
        # The safe constructor leaks these for a bad value behind an explicit tag.
        KeyError,
        IndexError,
        AttributeError,
    ):
        value, duplicates = None, []
    if merged:
        text = "merge keys (<<) are not supported."
        faults.add("V1", (), text, expected="keys written out", actual="merge key")
        faults.stop()
    content = _mapping(value)
    if content is None:
        text = "the file is not a readable YAML mapping without aliases."
        faults.add("V1", (), text, expected="mapping", actual="unreadable or not a mapping")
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
    read: bool = True  # False when the file may wire something that could not be read


def _header(document: Document, faults: Faults) -> tuple[str, str, int]:
    content = document.content
    for pointer in document.duplicates:
        at = tuple(pointer.split("/")[1:])
        faults.add("V1", at, "this key is repeated.", expected="one key", actual="repeated key")
    _keys(faults, content, _TOP_KEYS)
    version = content.get("pipeline_version")
    if type(version) is not int or version != 1:
        faults.add(
            "V1",
            ("pipeline_version",),
            "the version must be 1.",
            expected="integer 1",
            actual="missing" if version is None else kind_of(version),
        )
    name = content.get("name")
    if not isinstance(name, str) or _PIPELINE_NAME.fullmatch(name) is None:
        faults.add(
            "V1",
            ("name",),
            "a name of lower-case letters, digits, _ or - is required.",
            expected="name",
            actual=kind_of(name),
        )
        name = ""
    if document.task is None:
        given = kind_of(content.get("task"))
        faults.add("V1", ("task",), "the task name is required.", expected="string", actual=given)
    seed = content.get("seed", _DEFAULT_SEED)
    if type(seed) is not int or not 0 <= seed < 2**31:
        faults.add(
            "V1",
            ("seed",),
            "the seed must be a whole number from 0.",
            expected="integer from 0",
            actual=kind_of(seed),
        )
        seed = _DEFAULT_SEED
    return name, document.task or "", seed


def _config(
    block: Block, value: object, faults: Faults, at: tuple[object, ...]
) -> BaseModel | None:
    mapping = _mapping(value)
    model = block.descriptor.config_model
    fields = sorted(model.model_fields)
    if mapping is None:
        given = kind_of(value)
        text = "the config must be a mapping."
        faults.add("V1", at, text, expected="mapping", actual=given, next_tool="block_show")
        return None
    foreign = {key for key in mapping if key in _TASK_KEYS and key not in model.model_fields}
    for key in sorted(map(str, foreign)):
        faults.add(
            "V12",
            (*at, key),
            "this key belongs to the task file.",
            expected="config key",
            actual="task file key",
            choices=fields,
            next_tool="block_show",
        )
    try:
        return model.model_validate({k: v for k, v in mapping.items() if k not in foreign})
    except (Exception, SystemExit) as err:
        if not isinstance(err, ValidationError):
            if block.package is None:
                raise
            uses = f"{block.descriptor.name}@{block.descriptor.version}"
            text = f"the config check of the plugin block {uses} failed."
            faults.add("V1", at, text, expected="a config that the block reads", actual="fault")
            return None
        properties = model.model_json_schema().get("properties", {})
        for error in err.errors(include_input=False, include_context=False):
            location = error["loc"]
            known = bool(location) and location[0] in model.model_fields
            faults.add(
                "V1",
                (*at, *location),
                f"invalid config value ({error['type']}).",
                expected=_type_name(properties.get(str(location[0]))) if known else "known key",
                actual=error["type"],
                choices=None if known else fields,
                next_tool="block_show",
            )
        return None


def _type_name(schema: object) -> str:
    """The type name that a JSON Schema property gives, for example `array` or `integer`."""
    found = _mapping(schema) or {}
    options = found.get("anyOf")
    if isinstance(options, list):
        items: list[object] = list(options)  # pyright: ignore[reportUnknownArgumentType] - JSON Schema
        return " or ".join(_type_name(item) for item in items)
    name = found.get("type")
    return name if isinstance(name, str) else "valid value"


def _step(name: str, value: object, blocks: Mapping[str, Block], faults: Faults) -> _Draft:
    at: tuple[object, ...] = ("steps", name)
    draft = _Draft(name, None, None, {}, set())
    body = _mapping(value)
    if body is None:
        text = "a step must be a mapping."
        faults.add("V1", at, text, expected="mapping", actual=kind_of(value))
        draft.read = False
        return draft
    _keys(faults, body, _STEP_KEYS, *at)
    draft.read = all(key in _STEP_KEYS for key in body)  # an unknown key may be a misspelt `in`
    uses = body.get("uses")
    draft.block = blocks.get(uses) if isinstance(uses, str) else None
    if draft.block is None:
        faults.add(
            "V1",
            (*at, "uses"),
            "no block has this name and version.",
            expected="name@version of a block",
            actual="missing" if uses is None else "unknown block",
            choices=sorted(blocks),
            next_tool="block_list",
        )
    else:
        draft.config = _config(draft.block, body.get("config", {}), faults, (*at, "config"))
    wiring = _mapping(body.get("in", {}))
    if wiring is None:
        given = kind_of(body.get("in"))
        faults.add("V1", (*at, "in"), "`in` must be a mapping.", expected="mapping", actual=given)
        draft.read = False
        return draft
    for port, ref in wiring.items():
        draft.wired.add(str(port))
        parts = ref.split(".") if isinstance(ref, str) else []
        if len(parts) != 2:  # noqa: PLR2004 - "<step>.<output port>"
            faults.add(
                "V1",
                (*at, "in", port),
                "an input is <step>.<output port>.",
                expected="<step>.<output port>",
                actual=kind_of(ref),
                next_tool="block_show",
            )
            draft.read = False
            continue
        draft.refs[str(port)] = (parts[0], parts[1])
    return draft


def _fitting(drafts: Mapping[str, _Draft], accepts: list[str], but: str) -> list[str]:
    """The outputs of other steps that a port could take."""
    return [
        f"{name}.{output}"
        for name, draft in drafts.items()
        if name != but and draft.block is not None
        for output, kind in draft.block.descriptor.outputs.items()
        if kind in accepts
    ]


def _wiring(draft: _Draft, drafts: Mapping[str, _Draft], shape: Shape, faults: Faults) -> None:
    """Rules V1 (ports exist), V2 (types and required ports) and V4 (shape)."""
    block = draft.block
    if block is None:
        return
    at = ("steps", draft.name)
    if shape not in block.descriptor.shapes:
        faults.add(
            "V4",
            (*at, "uses"),
            "the block does not support the shape of the task.",
            expected=f"a block for {shape.value}",
            actual=" or ".join(item.value for item in block.descriptor.shapes),
            next_tool="block_list",
        )
    for port in sorted(draft.wired - set(block.descriptor.inputs)):
        faults.add(
            "V1",
            (*at, "in", port),
            "the block has no such input port.",
            expected="input port",
            actual="unknown port",
            choices=sorted(block.descriptor.inputs),
            next_tool="block_show",
        )
    for port, spec in block.descriptor.inputs.items():
        wanted = " or ".join(spec.accepts)
        fitting = _fitting(drafts, spec.accepts, draft.name)
        where = (*at, "in", port)
        if port not in draft.wired:
            if spec.required:
                text = "this required port is empty."
                faults.add("V2", where, text, expected=wanted, actual="empty", choices=fitting)
            continue
        if port not in draft.refs:
            continue
        step, output = draft.refs[port]
        source = drafts.get(step)
        if source is None:
            text = "no step has this name."
            faults.add("V1", where, text, expected=wanted, actual="unknown step", choices=fitting)
        elif source.block is not None:
            kind = source.block.descriptor.outputs.get(output)
            if kind is None:
                text = "that step has no such output port."
                faults.add(
                    "V1", where, text, expected=wanted, actual="unknown port", choices=fitting
                )
            elif kind not in spec.accepts:
                text = "the port does not accept this type."
                faults.add("V2", where, text, expected=wanted, actual=kind, choices=fitting)


def _order(drafts: Mapping[str, _Draft], faults: Faults) -> list[str]:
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
        text = "the steps form a cycle."
        faults.add("V3", ("steps",), text, expected="no cycle", actual="cycle")
        return []
    order: list[str] = []
    while sorter.is_active():
        for name in sorted(sorter.get_ready(), key=position.__getitem__):
            order.append(name)
            sorter.done(name)
    return order


def _roles(
    order: list[str], drafts: Mapping[str, _Draft], faults: Faults
) -> dict[tuple[str, str], frozenset[Split]]:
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
                faults.add(
                    "V5",
                    ("steps", name, "in", port),
                    text,
                    expected=f"rows for {spec.use}",
                    actual="none of those rows",
                )
            seen |= given
        rows_source = any(is_table(kind) for kind in descriptor.outputs.values())
        if descriptor.phase == "source" and rows_source:
            sources += 1
            if sources > 1:  # a run has one train file and one dev file
                text = "a pipeline has one source of rows."
                faults.add(
                    "V5", ("steps", name), text, expected="one source", actual="second source"
                )
        for port, kind in descriptor.outputs.items():
            if is_table(kind):
                holds[name, port] = frozenset(seen) if tables else wanted["apply"]
    return holds


def _wiring_repeated(pointer: str) -> bool:
    """True when a repeated key has hidden part of the wiring."""
    parts = pointer.split("/")[1:]
    return parts[:1] == ["steps"] and (len(parts) <= 2 or parts[2] == "in")  # noqa: PLR2004


def _outputs_used(drafts: Mapping[str, _Draft], others: list[_Draft], faults: Faults) -> None:
    """Rule V3 for unused outputs. `others` are the steps with a bad name.

    "Never used" is reported only when it is certain. A step of an unknown block still names what
    it takes under `in`, so its inputs count, and its own outputs are not judged. A step whose
    wiring cannot be read may take any output, so then nothing is reported.
    """
    every = [*drafts.values(), *others]
    if not all(draft.read for draft in every):
        return
    used = {ref for draft in every for ref in draft.refs.values()}
    for name, draft in drafts.items():
        if draft.block is None:
            continue
        for port, kind in draft.block.descriptor.outputs.items():
            if kind != CHAIN and (name, port) not in used:
                faults.add(
                    "V3",
                    ("steps", name),
                    f"the output {port} is never used.",
                    expected=f"a step that reads {port}",
                    actual="unused output",
                )


def _is_chain(draft: _Draft) -> bool:
    return draft.block is not None and CHAIN in draft.block.descriptor.outputs.values()


def _result(drafts: Mapping[str, _Draft], others: list[_Draft], faults: Faults) -> None:
    """Rule V8: one chain, with its comparators and a threshold fitted on what it freezes."""
    chains = [draft for draft in drafts.values() if _is_chain(draft)]
    # A step of an unknown block, or one with a bad name, may be the chain that seems missing.
    maybe = any(d.block is None for d in [*drafts.values(), *others]) or any(map(_is_chain, others))
    if len(chains) > 1 or not (chains or maybe):
        faults.add(
            "V8",
            ("steps",),
            "a pipeline ends in exactly one chain.",
            expected=f"one step that gives {CHAIN}",
            actual="several" if chains else "none",
            next_tool="block_list",
        )
    for chain in chains:
        assert chain.block is not None  # noqa: S101 - `_is_chain`
        ports = chain.block.descriptor.inputs
        if not any(MODELS in spec.accepts and port in chain.wired for port, spec in ports.items()):
            faults.add(
                "V8",
                ("steps", chain.name, "in", "baselines"),
                "the comparators of the shape are missing.",
                expected=MODELS,
                actual="empty",
                choices=_fitting(drafts, [MODELS], chain.name),
            )
        _threshold_source(chain, drafts, faults)


def _refs(draft: _Draft, *kinds: str) -> set[tuple[str, str]]:
    """What is wired to the input ports of `draft` that accept one of `kinds`."""
    assert draft.block is not None  # noqa: S101 - the caller has a block
    ports = draft.block.descriptor.inputs
    return {
        ref
        for port, ref in draft.refs.items()
        if port in ports and not set(kinds).isdisjoint(ports[port].accepts)
    }


def _bad_ref(ref: tuple[str, str], drafts: Mapping[str, _Draft], accepts: list[str]) -> bool:
    """True when the reference has a fault of its own (V1 or V2).

    A reference to a step of an unknown block has none: what it gives is not known.
    """
    source = drafts.get(ref[0])
    if source is None:
        return True
    return source.block is not None and source.block.descriptor.outputs.get(ref[1]) not in accepts


def _miswired(draft: _Draft, drafts: Mapping[str, _Draft]) -> bool:
    """True when an answer port of `draft` already has a fault of its own."""
    assert draft.block is not None  # noqa: S101 - the caller has a block
    for port, spec in draft.block.descriptor.inputs.items():
        if set(_ANSWERS).isdisjoint(spec.accepts):
            continue
        if port not in draft.wired:
            if spec.required:
                return True
        elif port not in draft.refs or _bad_ref(draft.refs[port], drafts, spec.accepts):
            return True
    return False


def _threshold_source(chain: _Draft, drafts: Mapping[str, _Draft], faults: Faults) -> None:
    """A threshold fitted on other predictions says nothing about the frozen ones."""
    assert chain.block is not None  # noqa: S101 - the caller has a block
    frozen = {ref for ref in _refs(chain, *_ANSWERS) if not _bad_ref(ref, drafts, list(_ANSWERS))}
    if not frozen:  # an empty or wrong output port is rule V2
        return
    for port, ref in chain.refs.items():
        spec = chain.block.descriptor.inputs.get(port)
        source = drafts.get(ref[0])
        if spec is None or THRESHOLD not in spec.accepts or source is None or source.block is None:
            continue
        if _bad_ref(ref, drafts, spec.accepts) or _miswired(source, drafts):
            continue
        if not frozen & _refs(source, *_ANSWERS):
            text = "this threshold was not fitted on the output that the chain freezes."
            faults.add(
                "V8",
                ("steps", chain.name, "in", port),
                text,
                expected="threshold of the frozen output",
                actual="threshold of another output",
            )


def check_pipeline(
    document: Document,
    shape: Shape | None,
    blocks: Mapping[str, Block],
    limits: LimitCheck | None = None,
) -> Pipeline:
    """Return the checked pipeline, else raise `OpFailure` with one item for each fault.

    `shape` is None when the file names no task: only the file itself is then checked.
    """
    faults = Faults()
    name, task, seed = _header(document, faults)
    steps = _mapping(document.content.get("steps"))
    if not steps:
        given = kind_of(document.content.get("steps"))
        text = "at least one step is required."
        faults.add("V1", ("steps",), text, expected="mapping of steps", actual=given)
        faults.stop()
    assert steps is not None  # noqa: S101 - `stop` raised otherwise
    drafts: dict[str, _Draft] = {}
    others: list[_Draft] = []  # bad names: these never run, and what they wire still counts
    for key, value in steps.items():
        if not isinstance(key, str) or _STEP_NAME.fullmatch(key) is None:
            text = "a step name matches ^[a-z][a-z0-9_]{0,31}$."
            faults.add("V1", ("steps", key), text, expected="step name", actual=kind_of(key))
            others.append(_step(str(key), value, blocks, Faults()))  # its own faults can wait
            continue
        drafts[key] = _step(key, value, blocks, faults)
        block = drafts[key].block
        if block is not None and key in _RESERVED and MODEL in block.descriptor.outputs.values():
            text = "this step name is reserved for a run folder."
            faults.add("V1", ("steps", key), text, expected="other name", actual="reserved name")
        if key in _DEVICE_NAMES:
            text = "this step name is a device name on Windows."
            faults.add("V1", ("steps", key), text, expected="other name", actual="device name")
    if shape is None:
        faults.stop()
    assert shape is not None  # noqa: S101 - a file with no task has a fault
    for draft in drafts.values():
        _wiring(draft, drafts, shape, faults)
    order = _order(drafts, faults)
    holds = _roles(order, drafts, faults)
    nodes = {n: Node(d.block, d.refs) for n, d in drafts.items() if d.block is not None}
    check_fitted_rows(order, nodes, holds, faults)
    check_served_steps(nodes, shape, faults)
    if not any(map(_wiring_repeated, document.duplicates)):
        _outputs_used(drafts, others, faults)
    _result(drafts, others, faults)
    if limits is not None:  # with the faults above, so that one answer lists every fault
        configured = [
            CheckedStep(name, draft.block, draft.config, draft.refs)
            for name, draft in drafts.items()
            if draft.block is not None and draft.config is not None
        ]
        limits({name: node.block for name, node in nodes.items()}, configured, faults)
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
