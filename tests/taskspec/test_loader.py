import datetime
from pathlib import Path
from typing import cast

import pytest
from jsonschema import Draft202012Validator
from pydantic import JsonValue

from subledger.core.errors import ErrorCode
from subledger.core.privacy import PrivacyClass
from subledger.taskspec.loader import TaskSpecError, load_task_file, validate_task_file
from tests.taskspec.conftest import EXAMPLE, Spec, WriteTask


def _section(spec: Spec, name: str) -> dict[str, JsonValue]:
    # cast: every section used here is a mapping in the example file
    return cast("dict[str, JsonValue]", spec[name])


def _found(path: Path) -> set[tuple[str, str]]:
    return {(issue.path, issue.code) for issue in validate_task_file(path)}


def _refused(path: Path) -> ErrorCode:
    with pytest.raises(TaskSpecError) as caught:
        load_task_file(path)
    return caught.value.code


def test_req_003_02_unknown_keys_rejected_with_pointer(
    example: Spec, write_task: WriteTask
) -> None:
    """Unknown keys, duplicate keys and M0 reserved keys are rejected."""
    example["budget_usd"] = "5.00"
    _section(example, "gate")["extra"] = 1
    _section(example, "privacy")["other"] = 1
    example["plugin"] = "x"
    example["checks"] = [{"name": "abc", "target": "output"}]
    example["context"] = [{"name": "c"}]
    path = write_task(example)
    assert _found(path) == {
        ("/budget_usd", "unknown_key"),
        ("/gate/extra", "unknown_key"),
        ("/privacy/other", "unknown_key"),
        ("/plugin", "reserved_key"),
        ("/checks", "reserved_key"),
        ("/context", "reserved_key"),
    }
    assert _refused(path) is ErrorCode.E_TASK_SPEC_INVALID

    text = EXAMPLE.read_text(encoding="utf-8").replace(
        "  coverage: 0.5\n", "  coverage: 0.5\n  coverage: 0.6\n"
    )
    path.write_text(text, encoding="utf-8", newline="\n")
    assert _found(path) == {("/gate/coverage", "duplicate_key")}

    # The safe loader refuses a Python tag.
    line = "description: Assign an expense category to a bank transaction."
    text = EXAMPLE.read_text(encoding="utf-8")
    assert text.count(line) == 1
    tagged = text.replace(line, "description: !!python/tuple [a]")
    path.write_text(tagged, encoding="utf-8", newline="\n")
    assert _found(path) == {("", "yaml_syntax")}


def test_req_003_03_name_rules_and_dir_match(example: Spec, write_task: WriteTask) -> None:
    """`name` matches the pattern and equals the directory name."""
    example["name"] = "other-task"
    assert _found(write_task(example)) == {("/name", "name_dir_mismatch")}
    example["name"] = "Bad_Name"
    assert ("/name", "bad_name") in _found(write_task(example))


def test_req_003_11_max_params_cap(example: Spec, write_task: WriteTask) -> None:
    """`max_params` above 9e9 is refused, and it defaults to 9e9."""
    example["limits"] = {"max_params": 9_000_000_001}
    assert _refused(write_task(example)) is ErrorCode.E_MODEL_TOO_LARGE
    del example["limits"]
    assert load_task_file(write_task(example)).limits.max_params == 9_000_000_000


def test_req_003_13_cloud_teacher_on_local_only_refused(
    example: Spec, write_task: WriteTask
) -> None:
    """A cloud teacher needs a privacy class and allow list that permit it."""
    example["teacher"] = {"kind": "cloud", "name": "vendor-a"}
    assert _refused(write_task(example)) is ErrorCode.E_PRIVACY_REFUSED
    del example["privacy"]
    assert _refused(write_task(example)) is ErrorCode.E_PRIVACY_REFUSED
    example["privacy"] = {"class": "cloud_allowed", "allow": ["vendor-b"]}
    assert _refused(write_task(example)) is ErrorCode.E_PRIVACY_REFUSED
    example["privacy"] = {"class": "cloud_allowed", "allow": ["vendor-a"]}
    spec = load_task_file(write_task(example))
    assert spec.privacy.privacy_class is PrivacyClass.CLOUD_ALLOWED


def test_req_003_14_gate_floors_coverage_margin(example: Spec, write_task: WriteTask) -> None:
    """Floors, coverage, error rate, margin and minimum counts are range checked."""
    good = dict(_section(example, "gate"))
    cases: list[tuple[dict[str, JsonValue], tuple[str, str]]] = [
        ({"floors": {"macro_f1": 0.5, "mrr": 0.5}}, ("/gate/floors/mrr", "unknown_metric")),
        ({"floors": {"macro_f1": 1.5}}, ("/gate/floors/macro_f1", "bad_threshold")),
        ({"floors": {"accuracy": 0.5}}, ("/gate/floors", "bad_gate")),
        ({"coverage": 0.0}, ("/gate/coverage", "bad_threshold")),
        ({"coverage": 1.1}, ("/gate/coverage", "bad_threshold")),
        ({"max_accepted_error": -0.1}, ("/gate/max_accepted_error", "bad_threshold")),
        ({"baseline_margin": 1.1}, ("/gate/baseline_margin", "bad_threshold")),
        ({"min_holdout_rows": 0}, ("/gate/min_holdout_rows", "bad_threshold")),
        ({"min_holdout_rows": True}, ("/gate/min_holdout_rows", "bad_type")),
        ({"min_units": 0}, ("/gate/min_units", "bad_threshold")),
    ]
    for change, expected in cases:
        example["gate"] = {**good, **change}
        assert _found(write_task(example)) == {expected}, change
    for required in ("max_accepted_error", "min_holdout_rows"):
        example["gate"] = {key: value for key, value in good.items() if key != required}
        assert _found(write_task(example)) == {(f"/gate/{required}", "missing_key")}


def test_req_003_16_split_percents_and_group_by(example: Spec, write_task: WriteTask) -> None:
    """Percents sum to 100; `time` needs a date field; `group` needs `group_by`."""
    percents: dict[str, JsonValue] = {"train": 70, "dev": 15, "holdout": 15}
    cases: list[tuple[dict[str, JsonValue], tuple[str, str]]] = [
        ({**percents, "train": 71, "time_field": "date"}, ("/split", "bad_split")),
        ({"train": 100, "dev": 0, "holdout": 0, "time_field": "date"}, ("/split", "bad_split")),
        (percents, ("/split/time_field", "time_field_missing")),
        ({**percents, "time_field": "description"}, ("/split/time_field", "time_field_missing")),
        (
            {**percents, "time_field": "date", "group_by": ["description"]},
            ("/split/group_by", "bad_split"),
        ),
        ({**percents, "method": "group"}, ("/split/group_by", "group_by_missing")),
        (
            {**percents, "method": "group", "group_by": ["nope"]},
            ("/split/group_by", "group_by_missing"),
        ),
        (
            {**percents, "method": "random", "allow_random": True, "group_by": ["date"]},
            ("/split/group_by", "bad_split"),
        ),
        ({**percents, "method": "random"}, ("/split/allow_random", "random_split_not_allowed")),
    ]
    for split, expected in cases:
        example["split"] = split
        assert _found(write_task(example)) == {expected}, split
    example["split"] = {**percents, "time_field": "date"}
    assert load_task_file(write_task(example)).split.method == "time"


def test_req_003_28_split_by_date(example: Spec, write_task: WriteTask) -> None:
    """Two ordered dates replace the percents of a `time` split, and nothing else changes."""
    dates: dict[str, JsonValue] = {
        "dev_from": "2026-02-01",
        "holdout_from": "2026-06-01",
        "time_field": "date",
    }
    for change in (
        {"holdout_from": "2026-02-01"},
        {"dev_from": "2026-2-1"},
        {"dev_from": None},
        {"train": 70},
        {"method": "random", "allow_random": True},
    ):
        example["split"] = {**dates, **change}
        assert _found(write_task(example)) == {("/split", "bad_split")}, change
    example["split"] = {"holdout_from": "2026-06-01", "time_field": "date"}
    assert _found(write_task(example)) == {("/split", "bad_split")}
    example["split"] = dates
    assert load_task_file(write_task(example)).split.holdout_from == "2026-06-01"

    percents: dict[str, JsonValue] = {"train": 70, "dev": 15, "holdout": 15, "time_field": "date"}
    example["split"] = percents
    dumped = load_task_file(write_task(example)).split.model_dump(mode="json")
    assert not {"dev_from", "holdout_from"} & set(dumped)  # so `spec_hash` is what it was
    example["split"] = {**percents, "dev_from": None, "holdout_from": None}
    assert load_task_file(write_task(example)).split.train == 70


def test_req_003_20_label_field_required_and_scored(example: Spec, write_task: WriteTask) -> None:
    """`scored_fields` is exactly the label field and nothing is ignored."""
    good = dict(_section(example, "metric"))
    changes: list[dict[str, JsonValue]] = [
        {"scored_fields": []},
        {"scored_fields": ["other"]},
        {"scored_fields": ["category", "other"]},
        {"ignore_fields": [{"field": "category", "reason": "no"}]},
    ]
    for change in changes:
        example["metric"] = {**good, **change}
        assert {code for _, code in _found(write_task(example))} == {"field_not_scored"}, change


def test_req_003_26_full_example_loads() -> None:
    """The full example of SPEC-003 section 1.6 loads unchanged."""
    spec = load_task_file(EXAMPLE)
    assert spec.name == "classify-expense"
    assert validate_task_file(EXAMPLE) == []
    row: dict[str, JsonValue] = {
        "date": "2026-01-02",
        "description": "COFFEE 1",
        "amount": {"amount_minor": 450, "currency": "USD"},
    }
    assert Draft202012Validator(spec.input_schema).is_valid(row)


def test_req_003_21_all_issues_returned(example: Spec, write_task: WriteTask) -> None:
    """REQ-003-21: `validate_task_file` returns all issues of a file in one call. A bad or
    missing key in a section does not hide the other problems of that section."""
    example["budget_usd"] = "5.00"
    example["version"] = 0
    example["description"] = datetime.date(2026, 1, 1)  # YAML reads an unquoted date
    gate = _section(example, "gate")
    del gate["max_accepted_error"]
    gate["coverage"] = 1.5
    gate["floors"] = {"macro_f1": 0.5, "mrr": 0.5}
    example["metric"] = {"primary": "macro_f1", "scored_fields": [], "extra": 1}
    example["limits"] = {"max_params": 9_000_000_001, "max_latency_ms": "x"}
    example["split"] = {"method": "time", "train": 70, "dev": 15, "holdout": "x"}
    path = write_task(example)

    assert _found(path) == {
        ("/budget_usd", "unknown_key"),
        ("/version", "bad_version"),
        ("/description", "bad_type"),
        ("/gate/max_accepted_error", "missing_key"),
        ("/gate/coverage", "bad_threshold"),
        ("/gate/floors/mrr", "unknown_metric"),
        ("/metric/extra", "unknown_key"),
        ("/metric/scored_fields", "field_not_scored"),
        ("/limits/max_latency_ms", "bad_type"),
        ("/limits/max_params", "model_too_large"),
        ("/split/holdout", "bad_type"),
        ("/split/time_field", "time_field_missing"),
    }
    assert _refused(path) is ErrorCode.E_MODEL_TOO_LARGE
