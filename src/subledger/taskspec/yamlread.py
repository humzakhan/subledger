"""Safe YAML reading that reports duplicate keys with their JSON pointers (REQ-003-02)."""

from typing import Final

import yaml

__all__ = ["read_yaml"]


def _duplicates(node: yaml.Node, pointer: str, found: list[str]) -> None:
    """Walk the node tree. Without aliases no node is visited twice."""
    if isinstance(node, yaml.MappingNode):
        seen: set[tuple[str, str]] = set()
        for key, value in node.value:
            if not isinstance(key, yaml.ScalarNode):
                continue  # the safe constructor refuses an unhashable key
            child = f"{pointer}/{key.value.replace('~', '~0').replace('/', '~1')}"
            if (key.tag, key.value) in seen:
                found.append(child)
            seen.add((key.tag, key.value))
            _duplicates(value, child, found)
    elif isinstance(node, yaml.SequenceNode):
        for index, item in enumerate(node.value):
            _duplicates(item, f"{pointer}/{index}", found)


_MAX_DEPTH: Final = 32  # mappings and lists inside each other
_MAX_FAULTS: Final = 50


def _bounded(text: str) -> None:
    """Refuse aliases, and nesting deeper than the limit, before a node tree is built."""
    depth = 0
    for event in yaml.parse(text, Loader=yaml.SafeLoader):
        if isinstance(event, yaml.AliasEvent):
            msg = "YAML aliases are not supported"
            raise ValueError(msg)
        depth += isinstance(event, yaml.CollectionStartEvent)
        depth -= isinstance(event, yaml.CollectionEndEvent)
        if depth > _MAX_DEPTH:
            msg = "YAML is nested too deeply"
            raise ValueError(msg)


def read_yaml(text: str) -> tuple[object, list[str]]:
    """Return the document built by the safe loader, and the pointer of each duplicate key.

    Raise `ValueError` for any alias, as expanding shared nodes can take exponential time, and for
    nesting deeper than the limit. At most 50 pointers are returned.
    """
    _bounded(text)
    found: list[str] = []
    root = yaml.compose(text, Loader=yaml.SafeLoader)
    if root is not None:
        _duplicates(root, "", found)
    return yaml.safe_load(text), found[:_MAX_FAULTS]
