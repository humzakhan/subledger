import pytest
from pydantic import ValidationError

from subledger.checks.base import CheckResult, CheckStatus, Target


def test_req_005_01_result_code_rules() -> None:
    """REQ-005-01: `CheckResult` MUST have `code` set when `status` is `fail` and `None` when it
    is `pass`, and its `status` MUST be only `pass` or `fail`."""
    ok = CheckResult(check="c", target=Target.LABEL, status=CheckStatus.PASS)
    assert ok.code is None
    failed = CheckResult(check="c", target=Target.LABEL, status=CheckStatus.FAIL, code="x")
    assert failed.code == "x"
    for bad in (
        {"status": "pass", "code": "x"},
        {"status": "fail"},
        {"status": "skip"},
        {"status": "skip", "code": "x"},
    ):
        with pytest.raises(ValidationError):
            CheckResult.model_validate({"check": "c", "target": "label", **bad})
