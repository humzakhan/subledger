"""REQ-004-26 and 004-27. All data is synthetic."""

import itertools
from collections.abc import Mapping
from pathlib import Path

import pytest
import yaml
from pydantic import JsonValue

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.shapes.enums import Shape
from subledger.shapes.match import match_units, unit_value
from subledger.shapes.registry import get_descriptor, require_implemented
from subledger.taskspec.loader import load_task_file, validate_task_file

EXAMPLE = Path(__file__).parents[2] / "tasks" / "examples" / "match-transfers" / "task.yaml"


def _money(amount_minor: int, currency: str = "USD") -> dict[str, JsonValue]:
    return {"amount_minor": amount_minor, "currency": currency}


def _record(record_id: str, amount_minor: int, currency: str = "USD") -> dict[str, JsonValue]:
    return {"record_id": record_id, "amount": _money(amount_minor, currency)}


def test_req_004_26_config(tmp_path: Path) -> None:
    """The task loader MUST accept a Match task with the config of section 1.4a and MUST return
    one issue for each fault in it."""
    spec = load_task_file(EXAMPLE)
    assert spec.shape is Shape.MATCH

    descriptor = get_descriptor(Shape.MATCH)
    assert descriptor.implemented_in == "M3"
    assert descriptor.recipe is None
    assert descriptor.allowed_metrics == ["unit_precision", "unit_recall"]
    assert descriptor.default_primary == "unit_recall"
    with pytest.raises(SubledgerError) as refused:  # what `run start` calls
        require_implemented(Shape.MATCH)
    assert refused.value.code is ErrorCode.E_SHAPE_NOT_IMPLEMENTED

    path = tmp_path / "match-transfers" / "task.yaml"
    path.parent.mkdir()
    text = EXAMPLE.read_text(encoding="utf-8")

    def found(section: str, values: Mapping[str, object]) -> list[tuple[str, str]]:
        """The issues of the example task with `values` set in one section."""
        document = yaml.safe_load(text)
        document[section] = {**document[section], **values}
        path.write_text(yaml.safe_dump(document), encoding="utf-8", newline="\n")
        return sorted((issue.path, issue.code) for issue in validate_task_file(path))

    assert found("shape_config", {}) == []
    config_faults: list[tuple[str, JsonValue]] = [
        ("cardinality", "many_to_one"),
        ("amount_field", "description"),
        ("date_field", "description"),
        ("text_fields", []),
        ("text_fields", ["amount"]),
        ("unit_fields", ["missing"]),
        ("window_days", 3),
    ]
    for key, value in config_faults:
        assert found("shape_config", {key: value}) == [
            (f"/shape_config/{key}", "shape_config_invalid")
        ], key
    # Two faults give two issues.
    assert len(found("shape_config", {"cardinality": None, "unit_fields": []})) == 2

    records = yaml.safe_load(text)["input_schema"]["properties"]
    for name in ("case_id", "record_id", "link_id"):
        properties = {"properties": {**records, name: {"type": "string"}}}
        assert found("input_schema", properties) == [
            (f"/input_schema/properties/{name}", "shape_config_invalid")
        ]
    assert found("output_schema", {"additionalProperties": True}) == [
        ("/output_schema", "shape_config_invalid")
    ]
    # A missing, wrong-type or invalid output_schema is one fault, so one issue.
    for broken, code in (
        ({}, "missing_key"),
        ({"output_schema": "links"}, "bad_type"),
        ({"output_schema": {"type": "wat"}}, "schema_invalid"),
    ):
        document = yaml.safe_load(text)
        del document["output_schema"]
        path.write_text(yaml.safe_dump({**document, **broken}), encoding="utf-8", newline="\n")
        assert [(i.path, i.code) for i in validate_task_file(path)] == [("/output_schema", code)]
    assert found("metric", {"scored_fields": ["amount"]}) == [
        ("/metric/scored_fields", "field_not_scored")
    ]
    assert found("metric", {"secondary": ["accuracy"]}) == [
        ("/metric/secondary/0", "unknown_metric")
    ]
    for split in ({"group_by": ["account"]}, {"method": "group"}):
        assert found("split", split) == [("/split/group_by", "bad_split")]


def test_req_004_27_units() -> None:
    """`match_units` MUST return the units of ADR-027 decision 5, with the same result for any
    order of records and links."""
    # The worked example of ADR-027: two units, one of them with a true link.
    records = [
        _record("A", -100_00),
        _record("B", 100_00),
        _record("C", -100_00),
        _record("D", 40_00),
    ]
    assert match_units(records, [["A", "B"]], ["amount"]) == [["A", "B", "C"], ["D"]]

    # A true link joins records of different amounts; a currency keeps amounts apart.
    records = [
        _record("A", -500),
        _record("B", 495),
        _record("C", 500),
        _record("D", 500, "EUR"),
        _record("E", 7),
    ]
    links = [["B", "A"], ["E", "D"]]
    expected = [["A", "B", "C"], ["D", "E"]]
    for order in itertools.permutations(records):
        assert match_units(order, links, ["amount"]) == expected
        assert match_units(order, [link[::-1] for link in links[::-1]], ["amount"]) == expected

    # With no `unit_fields` value a record is joined by links only.
    assert match_units([{"record_id": "B"}, {"record_id": "A"}], [], ["amount"]) == [["A"], ["B"]]
    with pytest.raises(SubledgerError) as unknown:
        match_units([_record("A", 1)], [["A", "Z"]], ["amount"])
    assert unknown.value.code is ErrorCode.E_VALIDATION

    # `unit_value` is that comparison, for a caller that counts distinct values (SPEC-007).
    assert unit_value(_record("A", -500), ["amount"]) == unit_value(_record("B", 500), ["amount"])
    assert unit_value(_record("C", 500, "EUR"), ["amount"]) != unit_value(
        _record("B", 500), ["amount"]
    )
    assert unit_value({"record_id": "A"}, ["amount"]) is None
