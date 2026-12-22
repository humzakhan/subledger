"""REQ-002-05 and REQ-002-06: exit code values, the mapping and the precedence."""

from subledger.core import ErrorCode, ErrorItem, ExitCode, exit_code_for
from subledger.core.exitcodes import EXIT_FOR_ERROR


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
