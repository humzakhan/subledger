from pydantic import JsonValue

from subledger.checks.base import CheckContext, CheckResult, CheckStatus, Target
from subledger.checks.registry import get_check
from subledger.taskspec.models import TaskSpec
from subledger.taskspec.schemas import inject_money


def _run(
    name: str,
    task: TaskSpec,
    value: dict[str, JsonValue],
    params: dict[str, JsonValue] | None = None,
) -> CheckResult:
    check = get_check(name)
    context = CheckContext(
        target=Target.LABEL,
        input={},
        value=value,
        task=task,
        tables={},
        params=check.ParamsModel.model_validate(params or {}),
    )
    return check().run(context)


def test_req_005_08_schema_valid(task: TaskSpec) -> None:
    """REQ-005-08: `schema_valid` MUST fail with `schema_invalid` and the JSON pointer of the
    offending field for a value that violates `output_schema`, including a Money with a float
    `amount_minor`."""
    schema = inject_money(
        {
            "type": "object",
            "required": ["category"],
            "properties": {"category": {"type": "string"}, "fee": {"$ref": "#/$defs/money"}},
        }
    )
    spec = task.model_copy(update={"output_schema": schema})
    money: dict[str, JsonValue] = {"amount_minor": 5, "currency": "USD"}
    assert _run("schema_valid", spec, {"category": "a", "fee": money}).status is CheckStatus.PASS
    cases: tuple[tuple[dict[str, JsonValue], str], ...] = (
        ({"category": 1}, "/category"),
        ({}, "/category"),
        ({"category": "a", "fee": {**money, "amount_minor": 5.0}}, "/fee/amount_minor"),
    )
    for value, pointer in cases:
        result = _run("schema_valid", spec, value)
        assert (result.code, result.field) == ("schema_invalid", pointer)


def test_req_005_09_label_in_set(task: TaskSpec) -> None:
    """REQ-005-09: `label_in_set` MUST pass only for an exact, case-sensitive member of the label
    set, and MUST fail with `label_missing` when the field is absent."""
    assert _run("label_in_set", task, {"category": "meals"}).status is CheckStatus.PASS
    for wrong in ("Meals", "meals ", "other", 1, None):
        assert _run("label_in_set", task, {"category": wrong}).code == "label_not_in_set"
    assert _run("label_in_set", task, {}).code == "label_missing"
    override: dict[str, JsonValue] = {"values": ["other"]}
    assert _run("label_in_set", task, {"category": "other"}, override).status is CheckStatus.PASS


def test_req_005_10_money_wellformed(task: TaskSpec) -> None:
    """REQ-005-10: `money_wellformed` MUST fail for `amount_minor` that is a float, a bool or a
    string, and for an unknown currency, and MUST pass for a valid Money."""
    good: dict[str, JsonValue] = {"amount_minor": -250, "currency": "USD"}
    assert _run("money_wellformed", task, {"fee": good}).status is CheckStatus.PASS
    for patch in ({"amount_minor": 2.0}, {"amount_minor": True}, {"amount_minor": "250"}):
        result = _run("money_wellformed", task, {"lines": [{**good, **patch}]})
        assert (result.code, result.field) == ("money_malformed", "/lines/0")
    assert _run("money_wellformed", task, {"fee": {**good, "currency": "ZZZ"}}).code == (
        "money_malformed"
    )
    named: dict[str, JsonValue] = {"fields": ["/fee"]}
    assert _run("money_wellformed", task, {}, named).code == "money_malformed"
