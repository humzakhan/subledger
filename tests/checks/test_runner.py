import pytest
from pydantic import BaseModel, JsonValue

from subledger.checks import registry
from subledger.checks.base import CheckContext, CheckResult, CheckStatus, NoParams, Target
from subledger.checks.runner import CheckItem, ratio_bp, run_checks
from subledger.taskspec.models import CheckRef, TaskSpec
from subledger.taskspec.schemas import inject_money


class _Raises:
    name = "raises"
    targets = frozenset({Target.OUTPUT})
    ParamsModel = NoParams

    @classmethod
    def covers(cls, params: BaseModel, task: TaskSpec) -> frozenset[str]:
        return frozenset()

    @classmethod
    def required_tables(cls, params: BaseModel) -> frozenset[str]:
        return frozenset()

    def run(self, ctx: CheckContext) -> CheckResult:
        raise RuntimeError(f"boom {ctx.value}")


def _items(*labels: str) -> list[CheckItem]:
    return [
        CheckItem(row_ref=f"r{number}", input={}, value={"category": label})
        for number, label in enumerate(labels)
    ]


def _with(task: TaskSpec, *names: str) -> TaskSpec:
    refs = [CheckRef(name=name, target="output") for name in names]
    return task.model_copy(update={"checks": refs})


def test_req_005_16_exception_fails_closed(task: TaskSpec, monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-005-16: `run_checks` MUST turn an exception inside a check into a `fail` result with
    code `check_error` and MUST NOT pass the row."""
    monkeypatch.setitem(registry.CHECKS, _Raises.name, _Raises)
    rows, report = run_checks(_with(task, "raises"), Target.OUTPUT, _items("meals"), {})
    broken = rows[0].results[-1]
    assert (broken.status, broken.code) == (CheckStatus.FAIL, "check_error")
    assert not rows[0].ok
    assert report.n_rows_all_pass == 0


def test_req_005_17_order_and_pass_rate(task: TaskSpec) -> None:
    """REQ-005-17: `run_checks` MUST apply the checks for the target in the order they appear in
    `task.yaml`, and `pass_rate_bp` MUST equal `ratio_bp(n_rows_all_pass, n_items)` with half-up
    integer rounding."""
    spec = _with(task, "money_wellformed", "schema_valid", "label_in_set")
    rows, report = run_checks(spec, Target.OUTPUT, _items("meals", "travel", "nope"), {})
    assert [r.check for r in rows[0].results] == [
        "money_wellformed",
        "schema_valid",
        "label_in_set",
    ]
    assert (report.n_items, report.n_rows_all_pass, report.pass_rate_bp) == (3, 2, 6667)
    assert (ratio_bp(1, 20000), ratio_bp(0, 0)) == (1, 10000)
    assert report.per_check["label_in_set"].n_pass == 2
    assert report.per_check["label_in_set"].n_fail == 1


def test_req_005_18_uncovered_fields(task: TaskSpec) -> None:
    """REQ-005-18: `CheckReport.uncovered_fields` MUST list every `output_schema` property that
    no configured check of the target covers."""
    schema: dict[str, JsonValue] = {
        "type": "object",
        "properties": {
            "category": {"type": "string"},
            "note": {"type": "string"},
            "fee": {"$ref": "#/$defs/money"},
        },
    }
    spec = task.model_copy(update={"output_schema": inject_money(schema)})
    _, report = run_checks(spec, Target.OUTPUT, [], {})
    assert report.uncovered_fields == ["note"]
    assert report.pass_rate_bp == 10000


def test_req_005_19_report_has_no_row_values(task: TaskSpec) -> None:
    """REQ-005-19: `CheckReport` MUST contain no `detail` and no row values, and
    `CheckResult.detail` MUST be dropped by `CheckResult.public()` which every surface uses."""
    _, report = run_checks(task, Target.OUTPUT, _items("secret-label"), {})
    assert "secret-label" not in report.model_dump_json()
    assert "detail" not in report.model_dump_json()
    result = CheckResult(
        check="c",
        target=Target.OUTPUT,
        status=CheckStatus.FAIL,
        code="x",
        detail={"value": "secret-label"},
    )
    assert result.public().detail is None
    assert "secret-label" not in result.public().model_dump_json()
