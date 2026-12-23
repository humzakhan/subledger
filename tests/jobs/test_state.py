"""The job state machine (SPEC-008 section 1.1)."""

import pytest

from subledger.core import ErrorCode, SubledgerError
from subledger.jobs.models import JobState, check_transition

_ALLOWED = {
    "queued": {"running", "cancelling", "failed"},
    "running": {"succeeded", "failed", "cancelling"},
    "cancelling": {"cancelled", "succeeded", "failed"},
    "succeeded": set[str](),
    "failed": set[str](),
    "cancelled": set[str](),
}


def test_req_008_01_transition_table() -> None:
    """REQ-008-01: The job state machine MUST accept exactly the transitions in section 1.1, and
    a transition out of a terminal state MUST raise."""
    assert {state.value for state in JobState} == set(_ALLOWED)
    for source in JobState:
        for target in JobState:
            if target.value in _ALLOWED[source]:
                check_transition(source, target)
                continue
            with pytest.raises(SubledgerError) as raised:
                check_transition(source, target)
            assert raised.value.code is ErrorCode.E_INTERNAL
