"""The Match shape: cases, links, units and `shape_config` validation (ADR-027).

A case is a closed set of records and its label is its set of links. `match_units` is shared by
the carve and the scorer, so the two always count the same units.
"""

from collections.abc import Mapping, Sequence
from typing import Final

from pydantic import JsonValue

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import canonical_json
from subledger.shapes.configs import (
    config_issue,
    properties_of,
    string_property,
    strings,
    unknown_keys,
)
from subledger.shapes.descriptors import ConfigIssue, RungDescriptor, ShapeDescriptor
from subledger.shapes.enums import RungKind, Shape

__all__ = [
    "ALLOWED_METRICS",
    "DEFAULT_PRIMARY",
    "LINKS_FIELD",
    "MATCH_DESCRIPTOR",
    "RESERVED_PROPERTIES",
    "match_units",
    "schema_issues",
    "unit_value",
    "validate_config",
]

ALLOWED_METRICS: Final[tuple[str, ...]] = ("unit_precision", "unit_recall")
DEFAULT_PRIMARY: Final = "unit_recall"
LINKS_FIELD: Final = "links"
# Columns of a Match source file that are not record properties (SPEC-006 section 1.3a).
RESERVED_PROPERTIES: Final[tuple[str, ...]] = ("case_id", "record_id", "link_id")

_CONFIG_KEYS: Final = frozenset(
    {"cardinality", "amount_field", "date_field", "text_fields", "unit_fields"}
)
_CARDINALITY: Final = "one_to_one"
_MONEY_REF: Final = "#/$defs/money"
_OUTPUT_SCHEMA: Final[dict[str, JsonValue]] = {
    "type": "object",
    "additionalProperties": False,
    "required": [LINKS_FIELD],
    "properties": {
        LINKS_FIELD: {"type": "array", "items": {"type": "array", "items": {"type": "string"}}}
    },
}


def _property(schema: dict[str, JsonValue], name: JsonValue) -> dict[str, JsonValue]:
    """The schema of the property `name`, or {} when there is none."""
    found = properties_of(schema).get(name) if isinstance(name, str) else None
    return found if isinstance(found, dict) else {}


def validate_config(
    shape_config: dict[str, JsonValue],
    input_schema: dict[str, JsonValue],
    output_schema: dict[str, JsonValue],
) -> list[ConfigIssue]:
    """Return one issue for each fault in a Match `shape_config` (REQ-004-26)."""
    issues = unknown_keys(shape_config, _CONFIG_KEYS)
    if shape_config.get("cardinality") != _CARDINALITY:
        issues.append(config_issue("/cardinality", "cardinality must be one_to_one."))
    if _property(input_schema, shape_config.get("amount_field")).get("$ref") != _MONEY_REF:
        issues.append(
            config_issue("/amount_field", "amount_field must be a Money property of input_schema.")
        )
    date_field = string_property(input_schema, shape_config.get("date_field"))
    if date_field is None or date_field.get("format") != "date":
        issues.append(
            config_issue("/date_field", "date_field must be a date property of input_schema.")
        )
    text_fields = strings(shape_config.get("text_fields"))
    if not text_fields or any(string_property(input_schema, f) is None for f in text_fields):
        issues.append(
            config_issue("/text_fields", "text_fields must name string properties of input_schema.")
        )
    unit_fields = strings(shape_config.get("unit_fields"))
    if not unit_fields or any(name not in properties_of(input_schema) for name in unit_fields):
        issues.append(
            config_issue("/unit_fields", "unit_fields must name properties of input_schema.")
        )
    return issues


def schema_issues(
    input_schema: dict[str, JsonValue], output_schema: dict[str, JsonValue]
) -> list[ConfigIssue]:
    """The rules of section 1.4a on the two schemas. Each path is a pointer in `task.yaml`.

    The loader injects `$defs/money` into every schema, so `$defs` with only that name is allowed.
    """
    issues = [
        config_issue(
            f"/input_schema/properties/{name}", f"input_schema must not hold the property {name}."
        )
        for name in RESERVED_PROPERTIES
        if name in properties_of(input_schema)
    ]
    defs = output_schema.get("$defs", {})
    declared = {key: value for key, value in output_schema.items() if key != "$defs"}
    if declared != _OUTPUT_SCHEMA or not isinstance(defs, dict) or defs.keys() - {"money"}:
        issues.append(
            config_issue("/output_schema", "output_schema must be the Match block of SPEC-004.")
        )
    return issues


def _value_key(value: JsonValue) -> bytes:
    """What two values of a unit field are compared by. Money drops its sign (ADR-027)."""
    if isinstance(value, dict) and value.keys() == {"amount_minor", "currency"}:
        amount = value["amount_minor"]
        if isinstance(amount, int):
            return canonical_json({"amount_minor": abs(amount), "currency": value["currency"]})
    return canonical_json(value)


def unit_value(
    record: Mapping[str, JsonValue], unit_fields: Sequence[str]
) -> tuple[bytes, ...] | None:
    """What a record's `unit_fields` are compared by: equal values put records in one unit.

    Money drops its sign (ADR-027). None when `unit_fields` is empty or the record lacks one.
    """
    values = [record.get(name) for name in unit_fields]
    if not values or any(value is None for value in values):
        return None
    return tuple(_value_key(value) for value in values)


def _invalid(message: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, message)


def match_units(
    records: Sequence[Mapping[str, JsonValue]],
    links: Sequence[Sequence[str]],
    unit_fields: Sequence[str],
) -> list[list[str]]:
    """Return the units of one case as sorted lists of record IDs, in sorted order (REQ-004-27).

    Two records are in one unit when a true link joins them, or when they hold equal values in
    all of `unit_fields`, directly or through other records. A record that lacks one of those
    fields is joined by links only. `E_VALIDATION` for a repeated or missing `record_id`, or a
    link to a record that is not in the case.
    """
    parent: dict[str, str] = {}
    for record in records:
        record_id = record.get("record_id")
        if not isinstance(record_id, str) or record_id in parent:
            raise _invalid("Each record of a case needs its own record_id.")
        parent[record_id] = record_id

    def root(record_id: str) -> str:
        while parent[record_id] != record_id:
            parent[record_id] = parent[parent[record_id]]
            record_id = parent[record_id]
        return record_id

    def join(first: str, second: str) -> None:
        parent[root(first)] = root(second)

    for link in links:
        if any(record_id not in parent for record_id in link):
            raise _invalid("A link names a record that is not in the case.")
        for record_id in link[1:]:
            join(link[0], record_id)
    seen: dict[tuple[bytes, ...], str] = {}
    for record in records:
        key = unit_value(record, unit_fields)
        if key is None:
            continue
        record_id = str(record["record_id"])
        join(record_id, seen.setdefault(key, record_id))
    units: dict[str, list[str]] = {}
    for record_id in sorted(parent):
        units.setdefault(root(record_id), []).append(record_id)
    return sorted(units.values())


def _rung(order: int, kind: RungKind, model_ref: str | None) -> RungDescriptor:
    return RungDescriptor(order=order, kind=kind, model_ref=model_ref, min_milestone="M3")


MATCH_DESCRIPTOR: Final = ShapeDescriptor(
    shape=Shape.MATCH,
    title="Match",
    allowed_metrics=list(ALLOWED_METRICS),
    default_primary=DEFAULT_PRIMARY,
    evidence_kind="deterministic",
    implemented_in="M3",
    scoring_contract=(
        "The unit is a set of records in one case joined by a true link or by equal unit_fields, "
        "and a proposed link is right only when it joins exactly the records of a true link."
    ),
    ladder=[
        _rung(0, RungKind.RULES, None),
        _rung(1, RungKind.EMBEDDING_HEAD, "qwen3-embedding-0.6b"),
        _rung(2, RungKind.RERANKER, "gte-reranker-modernbert-base"),
        _rung(3, RungKind.RERANKER, "qwen3-reranker-0.6b"),
        _rung(4, RungKind.RERANKER, "qwen3-reranker-4b"),
    ],
    recipe=None,  # so `run start` refuses a Match task
    validate_config=validate_config,
)
