"""REQ-002-03, 002-05, 002-06 and 002-28: error codes, hints, exit codes and precedence."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from subledger.core import ErrorCode, ErrorItem, ExitCode, exit_code_for
from subledger.core.errors import DEFAULT_HINTS, RETRYABLE_CODES, SubledgerError
from subledger.core.exitcodes import EXIT_FOR_ERROR

SNAPSHOT = Path(__file__).resolve().parent / "snapshots" / "error_codes.json"


def _items(*codes: ErrorCode) -> list[ErrorItem]:
    return [ErrorItem(code=code, message="m", hint="h") for code in codes]


def test_req_002_05_exit_values_match_table() -> None:
    """REQ-002-05: ExitCode values 0 to 8, and each ErrorCode maps to its table exit code."""
    values = {member.name: int(member) for member in ExitCode}
    assert values == {
        "OK": 0,
        "INTERNAL": 1,
        "USAGE": 2,
        "CHECK_FAILED": 3,
        "GATE_FAILED": 4,
        "BUDGET": 5,
        "NEEDS_REVIEW": 6,
        "BACKEND": 7,
        "PRIVACY": 8,
    }
    assert set(EXIT_FOR_ERROR) == set(ErrorCode)
    assert EXIT_FOR_ERROR[ErrorCode.E_APPROVAL_REQUIRED] == 6
    assert EXIT_FOR_ERROR[ErrorCode.E_PRIVACY_REFUSED] == 8
    assert EXIT_FOR_ERROR[ErrorCode.E_INTERNAL] == 1


def test_req_002_06_precedence() -> None:
    """REQ-002-06: 0 for no errors, else the highest under 8 > 5 > 4 > 3 > 6 > 7 > 2 > 1."""
    assert exit_code_for([]) == 0
    one_code_per_exit = {
        8: ErrorCode.E_PRIVACY_REFUSED,
        5: ErrorCode.E_BUDGET_EXCEEDED,
        4: ErrorCode.E_GATE_FAILED,
        3: ErrorCode.E_CHECK_FAILED,
        6: ErrorCode.E_NEEDS_REVIEW,
        7: ErrorCode.E_JOB_FAILED,
        2: ErrorCode.E_USAGE,
        1: ErrorCode.E_INTERNAL,
    }
    order = [8, 5, 4, 3, 6, 7, 2, 1]
    for index, exit_value in enumerate(order):
        # Every code ranked below this one loses to it, whatever the input order.
        errors = _items(*(one_code_per_exit[v] for v in reversed(order[index:])))
        assert exit_code_for(errors) == exit_value


def test_req_002_03_every_code_has_hint() -> None:
    """REQ-002-03: `ErrorItem.code` MUST be an `ErrorCode` member and `ErrorItem.hint` MUST be
    non-empty for every code (`DEFAULT_HINTS` covers all codes)."""
    assert set(DEFAULT_HINTS) == set(ErrorCode)
    for code in ErrorCode:
        assert SubledgerError(code, "Message.").to_item().hint.strip()
    with pytest.raises(ValidationError):
        ErrorItem(code=ErrorCode.E_INTERNAL, message="m", hint=" ")
    with pytest.raises(ValidationError):
        ErrorItem.model_validate({"code": "E_NOT_A_CODE", "message": "m", "hint": "h"})


def test_req_002_28_champion_not_found() -> None:
    """REQ-002-28: `ErrorCode` MUST include `E_CHAMPION_NOT_FOUND` (exit 2, not retryable), and
    the error-code snapshot MUST include it."""
    code = ErrorCode("E_CHAMPION_NOT_FOUND")
    assert EXIT_FOR_ERROR[code] == 2
    assert code not in RETRYABLE_CODES
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    assert snapshot["E_CHAMPION_NOT_FOUND"] == {"exit": 2, "retryable": False}
