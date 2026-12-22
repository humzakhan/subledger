"""Gate part 3: validate the recorded agent session (SPEC-004 REQ-004-23, section 1.7)."""

from pathlib import Path

import pytest

from tools.agent_session.harness import LogLine, validate_log

_LOG = Path(__file__).resolve().parent / "fixtures/agent_session.jsonl"


def _recovered_log() -> str:
    """The whole flow, with one `predict run` refused (exit 2) and then repeated."""
    ds = {"ds_id": "ds_0000000000000001"}
    run = {"run_id": "run_0000000000000001"}
    predict = ["predict", "run", "--run", run["run_id"]]
    steps: list[tuple[list[str], int, dict[str, str], dict[str, str]]] = [
        (["project", "init", "."], 0, {}, {}),
        (["data", "carve", "rows.csv", "--provenance", "synthetic"], 0, ds, {}),
        (["run", "start", "--dataset", ds["ds_id"]], 0, run, ds),
        (["eval", "run", "--run", run["run_id"]], 0, {"report_id": "rep_0000000000000001"}, run),
        (predict, 2, {}, run),
        (predict, 0, {}, run),
        (["model", "promote", "--run", run["run_id"]], 4, {}, run),
    ]
    lines = (
        LogLine(
            seq=seq,
            actor="agent",
            argv=["subledger", *argv],
            exit_code=exit_code,
            ids_out=ids_out,
            ids_in=ids_in,
        )
        for seq, (argv, exit_code, ids_out, ids_in) in enumerate(steps, start=1)
    )
    return "".join(f"{line.model_dump_json()}\n" for line in lines)


def test_req_004_23_agent_session_log_valid(tmp_path: Path) -> None:
    """REQ-004-23: a test MUST validate the session log by the rules of section 1.7. Before it
    reads the fixture, the test MUST also check that the validator rejects one inline invalid log
    (an absolute path in `argv`) and accepts one inline log in which an exit-2 `predict run` is
    followed by a successful `predict run`. The test is skipped with a stated reason when the
    fixture is absent."""
    argv = ["cp", "/synthetic/task.yaml", "task.yaml"]
    line = LogLine(seq=1, actor="harness", argv=argv, exit_code=0, ids_out={}, ids_in={})
    invalid = tmp_path / "invalid.jsonl"
    invalid.write_text(f"{line.model_dump_json()}\n", encoding="utf-8")
    # A short log also misses the flow, so name the problem the path must cause.
    assert "line 1: holds an absolute path" in validate_log(invalid)
    recovered = tmp_path / "recovered.jsonl"
    recovered.write_text(_recovered_log(), encoding="utf-8")
    assert validate_log(recovered) == []
    if not _LOG.exists():
        pytest.skip("agent_session.jsonl not recorded yet")
    assert validate_log(_LOG) == []
