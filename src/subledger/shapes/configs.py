"""Small readers that the `shape_config` validators share."""

from pydantic import JsonValue

from subledger.shapes.descriptors import ConfigIssue

__all__ = ["config_issue", "properties_of", "string_property", "strings", "unknown_keys"]


def config_issue(path: str, message: str) -> ConfigIssue:
    return ConfigIssue(path=path, code="shape_config_invalid", message=message)


def unknown_keys(shape_config: dict[str, JsonValue], known: frozenset[str]) -> list[ConfigIssue]:
    """One issue for each key of `shape_config` that is not in `known`."""
    return [
        config_issue("/" + key.replace("~", "~0").replace("/", "~1"), "Unknown shape_config key.")
        for key in sorted(shape_config.keys() - known)
    ]


def properties_of(schema: dict[str, JsonValue]) -> dict[str, JsonValue]:
    properties = schema.get("properties")
    return properties if isinstance(properties, dict) else {}


def string_property(schema: dict[str, JsonValue], name: JsonValue) -> dict[str, JsonValue] | None:
    """Return the property `name` when it exists and has type "string"."""
    if not isinstance(name, str):
        return None
    prop = properties_of(schema).get(name)
    return prop if isinstance(prop, dict) and prop.get("type") == "string" else None


def strings(value: JsonValue) -> list[str] | None:
    """Return `value` as a list of non-empty strings, or None."""
    if not isinstance(value, list):
        return None
    items = [item for item in value if isinstance(item, str) and item]
    return items if len(items) == len(value) else None
