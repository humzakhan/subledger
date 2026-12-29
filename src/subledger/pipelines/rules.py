"""Rules V6 and V7 of SPEC-015: what the graph would let a step learn from, or need when served.

Both read the graph only. A run has one source of rows, so "which rows" is the set of splits.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from subledger.pipelines.faults import Faults
from subledger.pipelines.types import CHAIN, TABLE_TYPES, Block, Split
from subledger.shapes.enums import Shape

__all__ = ["Node", "check_fitted_rows", "check_served_steps"]


@dataclass(frozen=True, slots=True)
class Node:
    block: Block
    refs: Mapping[str, tuple[str, str]]  # port to (step, output port)


# The splits of the rows that the models behind an output were fitted on. None: cannot be named.
type _Fitted = frozenset[Split] | None

_ALL: frozenset[Split] = frozenset({"train", "dev"})
# The ports a model is fitted on, and the rows each receives.
_RECEIVED: Mapping[str, frozenset[Split]] = {
    "fit": frozenset({"train"}),
    "tune": frozenset({"dev"}),
}


def _join(found: list[_Fitted]) -> _Fitted:
    joined: frozenset[Split] = frozenset()
    for item in found:
        if item is None:
            return None
        joined |= item
    return joined


def check_fitted_rows(
    order: list[str],
    nodes: Mapping[str, Node],
    holds: Mapping[tuple[str, str], frozenset[Split]],
    faults: Faults,
) -> None:
    """V6: no `fit` port gets output of a model that was fitted on any of the rows it gets.

    `holds` gives the splits that each table output holds.
    """
    fitted: dict[tuple[str, str], _Fitted] = {}
    for name in order:
        node = nodes.get(name)
        if node is None:
            continue
        descriptor = node.block.descriptor
        for port, ref in node.refs.items():
            spec = descriptor.inputs.get(port)
            if spec is None or spec.use != "fit" or ref not in fitted:
                continue
            if nodes[ref[0]].block.descriptor.outputs[ref[1]] not in spec.accepts:
                continue  # rule V2 reports it
            behind = fitted[ref]
            # A `fit` port gets train rows only.
            if behind is None or "train" in behind:
                faults.add(
                    "V6",
                    ("steps", name, "in", port),
                    "this port would be fitted on output of a model that saw the same rows.",
                    expected="rows with no model behind them that was fitted on train rows",
                    actual="unknown rows" if behind is None else "fitted on the same rows",
                    choices=sorted(
                        f"{step}.{out}"
                        for (step, out), splits in holds.items()
                        if fitted.get((step, out)) == frozenset() and "train" in splits
                    ),
                )
        inputs = [fitted[ref] for ref in node.refs.values() if ref in fitted]
        behind = _join(inputs)
        if descriptor.phase == "fit" and behind is not None:
            read = [
                holds[ref] & _RECEIVED[spec.use]
                for port, ref in node.refs.items()
                if ref in holds
                and (spec := descriptor.inputs.get(port)) is not None
                and spec.use in _RECEIVED
            ]
            behind = behind.union(*read) if read else None
        for port, kind in descriptor.outputs.items():
            # A source gives rows. A model or another value from a source was fitted elsewhere.
            unknown = descriptor.phase == "source" and kind not in TABLE_TYPES
            fitted[name, port] = None if unknown else behind


def check_served_steps(nodes: Mapping[str, Node], shape: Shape, faults: Faults) -> None:
    """V7: every step between a new input and the frozen output can run at prediction time."""
    waiting: list[tuple[str, str]] = [
        ref
        for node in nodes.values()
        if CHAIN in node.block.descriptor.outputs.values()
        for port, ref in node.refs.items()
        if _is_served(node, port)
    ]
    seen: set[str] = set()
    while waiting:
        name, _ = waiting.pop()
        node = nodes.get(name)
        if name in seen or node is None or node.block.descriptor.phase == "source":
            continue
        seen.add(name)
        descriptor = node.block.descriptor
        at: tuple[object, ...] = ("steps", name)
        if descriptor.phase != "apply":
            faults.add(
                "V7",
                (*at, "uses"),
                "a served step cannot be a step that is fitted.",
                expected="apply",
                actual=descriptor.phase,
                next_tool="block_show",
            )
        for port, spec in descriptor.inputs.items():
            if descriptor.phase == "apply" and spec.use != "apply" and port in node.refs:
                faults.add(
                    "V7",
                    (*at, "in", port),
                    "a served step needs rows that a new input does not have.",
                    expected="apply",
                    actual=spec.use,
                    next_tool="block_show",
                )
        if descriptor.whole_batch and shape is Shape.CLASSIFY:
            faults.add(
                "V7",
                (*at, "uses"),
                "a Classify chain cannot serve a block that reads a whole batch.",
                expected="a block that answers each row alone",
                actual="whole_batch",
                next_tool="block_list",
            )
        waiting += [ref for port, ref in node.refs.items() if _is_served(node, port)]


def _is_served(node: Node, port: str) -> bool:
    """True when the port takes a table: that is the path a new input follows."""
    spec = node.block.descriptor.inputs.get(port)
    return spec is not None and any(kind in TABLE_TYPES for kind in spec.accepts)
