from typing import cast

from jsonschema import Draft202012Validator
from pydantic import JsonValue

from subledger.taskspec.loader import load_task_file, validate_task_file
from subledger.taskspec.schemas import strict_validator
from tests.taskspec.conftest import Spec, WriteTask


def test_req_003_08_money_named_fields_must_be_money(example: Spec, write_task: WriteTask) -> None:
    """Money-named properties use `$defs/money`, which rejects a float or string amount."""
    spec = load_task_file(write_task(example))
    for schema in (spec.input_schema, spec.output_schema):
        money = Draft202012Validator(
            {
                **schema,
                "type": "object",
                "required": [],
                "properties": {"m": {"$ref": "#/$defs/money"}},
                "additionalProperties": True,
            }
        )
        assert money.is_valid({"m": {"amount_minor": 1, "currency": "USD"}})
        assert not money.is_valid({"m": {"amount_minor": 1.5, "currency": "USD"}})
        assert not money.is_valid({"m": {"amount_minor": "1", "currency": "USD"}})
    # A whole-number float passes plain Draft 2020-12, so documents use the strict validator.
    whole = {"date": "2026-01-02", "description": "x", "amount": {"currency": "USD"}}
    strict = strict_validator(spec.input_schema)
    assert strict.is_valid({**whole, "amount": {"amount_minor": 1, "currency": "USD"}})
    assert not strict.is_valid({**whole, "amount": {"amount_minor": 1.0, "currency": "USD"}})

    # cast: `properties` is a mapping in the example file
    input_schema = cast("dict[str, JsonValue]", example["input_schema"])
    base = cast("dict[str, JsonValue]", input_schema["properties"])
    input_schema["properties"] = {
        **base,
        "total_count": {"type": "integer", "x-kind": "count"},
        "subtotal": {"type": "integer"},
    }
    assert validate_task_file(write_task(example)) == []

    input_schema["properties"] = {
        **base,
        "total_count": {"type": "integer"},
        "tax": {"type": "object", "properties": {"unit_price": {"type": "integer"}}},
    }
    assert {(i.path, i.code) for i in validate_task_file(write_task(example))} == {
        ("/input_schema/properties/total_count", "money_field_not_money"),
        ("/input_schema/properties/tax/properties/unit_price", "money_field_not_money"),
    }

    input_schema["properties"] = {**base, "note": {"type": "nonsense"}}
    assert {i.code for i in validate_task_file(write_task(example))} == {"schema_invalid"}

    # No schema may fetch a URL or read a file, and a nested `$id` must not redefine money.
    float_money: JsonValue = {
        "$id": "urn:w",
        "$defs": {"money": {"type": "number"}},
        "properties": {"fee": {"$ref": "#/$defs/money"}},
    }
    refused: list[tuple[JsonValue, str]] = [
        ({"$ref": "http://127.0.0.1:9/s.json"}, "$ref"),
        ({"$ref": "file:///tmp/s.json"}, "$ref"),
        ({"$schema": "http://json-schema.org/draft-07/schema#"}, "$schema"),
        ({"$dynamicRef": "#node"}, "$dynamicRef"),
        (float_money, "$id"),
    ]
    for prop, keyword in refused:
        input_schema["properties"] = {**base, "wrap": prop}
        assert {(i.path, i.code) for i in validate_task_file(write_task(example))} == {
            (f"/input_schema/properties/wrap/{keyword}", "schema_keyword_unsupported")
        }, keyword
