"""Gate part 3: validate the recorded agent session (SPEC-004 REQ-004-23, section 1.7)."""

from pathlib import Path

import pytest

from tools.agent_session.harness import LogLine, validate_log

_LOG = Path(__file__).resolve().parent / "fixtures/agent_session.jsonl"


def test_req_004_23_agent_session_log_valid(tmp_path: Path) -> None:
    """REQ-004-23: a test MUST validate the session log by the rules of section 1.7. Before it
    reads the fixture, the test MUST also check that the validator rejects one inline invalid log
    (an absolute path in `argv`). The test is skipped with a stated reason when the fixture is
    absent."""
    argv = ["cp", "/synthetic/task.yaml", "task.yaml"]
    line = LogLine(seq=1, actor="harness", argv=argv, exit_code=0, ids_out={}, ids_in={})
    invalid = tmp_path / "invalid.jsonl"
    invalid.write_text(f"{line.model_dump_json()}\n", encoding="utf-8")
    # A short log also misses the flow, so name the problem the path must cause.
    assert "line 1: holds an absolute path" in validate_log(invalid)
    listed = line.model_copy(update={"argv": ["cp", "a.csv,/synthetic/b.csv", "task.yaml"]})
    invalid.write_text(f"{listed.model_dump_json()}\n", encoding="utf-8")
    assert "line 1: holds an absolute path" in validate_log(invalid)
    # The M1 intake order (preset list, draft, profile, carve, plan, run, eval, champion).
    intake = [
        *("project init", "preset list", "task new", "data profile"),
        *("data carve --provenance=synthetic", "task plan", "run start", "eval run"),
        "model champion",
    ]
    session = tmp_path / "intake.jsonl"
    for skipped, problem in ((None, []), (3, ["the flow is missing, in order: data profile"])):
        commands = [text for number, text in enumerate(intake) if number != skipped]
        lines = [
            LogLine(
                seq=number,
                actor="agent",
                argv=["subledger", *text.split()],
                exit_code=2 if text == "model champion" else 0,
                ids_out={},
                ids_in={},
            ).model_dump_json()
            for number, text in enumerate(commands, start=1)
        ]
        session.write_text("".join(f"{item}\n" for item in lines), encoding="utf-8")
        assert validate_log(session, "m1") == problem
    if not _LOG.exists():
        pytest.skip("agent_session.jsonl not recorded yet")
    assert validate_log(_LOG) == []
