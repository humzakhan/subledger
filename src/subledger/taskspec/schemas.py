"""Checks on `input_schema` and `output_schema` (SPEC-003 section 1.3, REQ-003-08)."""

import re
from collections.abc import Iterator
from typing import Final, cast

from jsonschema import Draft202012Validator, validators
from jsonschema.exceptions import SchemaError
from pydantic import JsonValue

__all__ = [
    "MONEY_REF",
    "inject_money",
    "money_field_paths",
    "money_schema",
    "schema_is_valid",
    "strict_validator",
]

MONEY_REF: Final = "#/$defs/money"

_MONEY_NAME: Final = re.compile(r"(^|_)(amount|price|cost|fee|balance|total)(_|$)")
_REF_SIBLINGS: Final = frozenset({"$ref", "description"})
# Keywords whose value is a subschema, a list of subschemas or a mapping of subschemas.
_ONE: Final = (
    "items",
    "additionalProperties",
    "contains",
    "not",
    "if",
    "then",
    "else",
    "propertyNames",
    "unevaluatedItems",
    "unevaluatedProperties",
)
_MANY: Final = ("allOf", "anyOf", "oneOf", "prefixItems")
_NAMED: Final = ("properties", "patternProperties", "$defs", "definitions", "dependentSchemas")


def money_schema() -> dict[str, JsonValue]:
    """Return a new copy of the `$defs/money` definition."""
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["amount_minor", "currency"],
        "properties": {
            "amount_minor": {"type": "integer"},
            "currency": {"type": "string", "pattern": "^[A-Z]{3}$"},
        },
    }


def inject_money(schema: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """Return `schema` with `$defs/money` set, replacing any definition of that name."""
    defs = schema.get("$defs")
    others = defs if isinstance(defs, dict) else {}
    return {**schema, "$defs": {**others, "money": money_schema()}}


def _is_int(_checker: object, value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


_extend = validators.extend  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType] - jsonschema stubs leave `extend` untyped
# Draft 2020-12 counts 450.0 as an "integer". Money must not (REQ-003-08, ADR-004).
_StrictValidator: Final = cast(  # cast: `extend` returns a validator class
    "type[Draft202012Validator]",
    _extend(
        Draft202012Validator,
        type_checker=Draft202012Validator.TYPE_CHECKER.redefine("integer", _is_int),
    ),
)


def strict_validator(schema: dict[str, JsonValue]) -> Draft202012Validator:
    """Return the validator for documents of a task schema: a float is never an integer."""
    return _StrictValidator(schema)


def schema_is_valid(schema: dict[str, JsonValue]) -> bool:
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError:
        return False
    return True


def _pointer(base: str, token: str) -> str:
    return f"{base}/{token.replace('~', '~0').replace('/', '~1')}"


def _children(node: dict[str, JsonValue], path: str) -> Iterator[tuple[str, JsonValue]]:
    for key in _ONE:
        if key in node:
            yield _pointer(path, key), node[key]
    for key in _MANY:
        value = node.get(key)
        if isinstance(value, list):
            for index, item in enumerate(value):
                yield _pointer(_pointer(path, key), str(index)), item
    for key in _NAMED:
        value = node.get(key)
        if isinstance(value, dict):
            for name, item in value.items():
                # The injected money definition is exempt.
                if not (key == "$defs" and name == "money"):
                    yield _pointer(_pointer(path, key), name), item


def _is_money_or_count(prop: JsonValue) -> bool:
    if not isinstance(prop, dict):
        return False
    if prop.get("x-kind") == "count":
        return True
    return prop.get("$ref") == MONEY_REF and prop.keys() <= _REF_SIBLINGS


def money_field_paths(schema: JsonValue, path: str) -> Iterator[str]:
    """Yield the pointer of each money-named property that is not money and not a count."""
    if not isinstance(schema, dict):
        return
    properties = schema.get("properties")
    if isinstance(properties, dict):
        for name, prop in properties.items():
            if _MONEY_NAME.search(name) and not _is_money_or_count(prop):
                yield _pointer(_pointer(path, "properties"), name)
    for child_path, child in _children(schema, path):
        yield from money_field_paths(child, child_path)
