import pytest
from pydantic import BaseModel

from subledger.checks import registry
from subledger.checks.base import CheckContext, CheckResult, NoParams, Target, passed
from subledger.checks.registry import get_check
from subledger.checks.runner import validate_check_refs
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.taskspec.models import CheckRef, TaskSpec


def test_req_005_03_unknown_check_lists_names() -> None:
    """REQ-005-03: `get_check` MUST raise `E_CHECK_UNKNOWN` for an unknown name, and the hint
    MUST list the known names."""
    with pytest.raises(SubledgerError) as raised:
        get_check("nope")
    assert raised.value.code is ErrorCode.E_CHECK_UNKNOWN
    hint = raised.value.hint or ""
    assert all(name in hint for name in ("schema_valid", "label_in_set", "money_wellformed"))


class _NeedsTable:
    """A stand-in for a check with a context table (`account_exists` comes with Extract)."""

    name = "needs_table"
    targets = frozenset({Target.LABEL})
    ParamsModel = NoParams

    @classmethod
    def covers(cls, params: BaseModel, task: TaskSpec) -> frozenset[str]:
        return frozenset()

    @classmethod
    def required_tables(cls, params: BaseModel) -> frozenset[str]:
        return frozenset({"accounts"})

    def run(self, ctx: CheckContext) -> CheckResult:
        return passed(self.name, ctx)


def test_req_005_05_validate_check_refs(task: TaskSpec, monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-005-05: `validate_check_refs` MUST report an issue for each of: an unknown check name,
    params that fail the check's `ParamsModel` (including unknown keys), a target the check does
    not support, and a required context table that the task does not declare."""
    monkeypatch.setitem(registry.CHECKS, _NeedsTable.name, _NeedsTable)
    spec = task.model_copy(
        update={
            "checks": [
                CheckRef(name="nope", target="label"),
                CheckRef(name="label_in_set", target="label", params={"extra": 1}),
                CheckRef(name="needs_table", target="output"),
                CheckRef(name="schema_valid", target="output"),
            ]
        }
    )
    assert [(issue.path, issue.code) for issue in validate_check_refs(spec)] == [
        ("/checks/0/name", "check_unknown"),
        ("/checks/1/params", "check_params_invalid"),
        ("/checks/2/target", "check_target_unsupported"),
        ("/checks/2/params", "check_context_missing"),
    ]
