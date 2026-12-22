"""Gate part 3: validate the recorded agent session (SPEC-004 REQ-004-23, section 1.7)."""

from pathlib import Path

import pytest

from tools.agent_session.harness import validate_log

_LOG = Path(__file__).resolve().parent / "fixtures/agent_session.jsonl"


def test_req_004_23_agent_session_log_valid() -> None:
    """REQ-004-23: a test MUST validate the session log by the rules of section 1.7 and is
    skipped with a stated reason when the fixture is absent."""
    if not _LOG.exists():
        pytest.skip("agent_session.jsonl not recorded yet")
    assert validate_log(_LOG) == []
