"""Safe YAML reading that reports duplicate keys with their JSON pointers (REQ-003-02)."""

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


def read_yaml(text: str) -> tuple[object, list[str]]:
    """Return the document built by the safe loader, and the pointer of each duplicate key.

    Raise `ValueError` for any alias: expanding shared nodes can take exponential time.
    """
    events = yaml.parse(text, Loader=yaml.SafeLoader)
    if any(isinstance(event, yaml.AliasEvent) for event in events):
        msg = "YAML aliases are not supported"
        raise ValueError(msg)
    found: list[str] = []
    root = yaml.compose(text, Loader=yaml.SafeLoader)
    if root is not None:
        _duplicates(root, "", found)
    return yaml.safe_load(text), found
