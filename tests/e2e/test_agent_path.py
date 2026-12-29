"""An agent that has only the MCP tools of profile `research` (SPEC-015 section 1.11).

No model runs here: the tests walk the path an agent would walk, and try what it must not do.
All data is synthetic.
"""

import hashlib
import json
import os
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from subledger.cli.main import main
from subledger.testing.project import make_project
from tests.cli.conftest import TASK, write_task
from tests.surfaces.conftest import Serve, Server, serve, write_rows
from tools.synth_match.generator import generate_records, render_csv

__all__ = ["serve"]  # the fixture of the MCP tests, used here as it is

_MATCH_TASK = "match-transfers"
_EXAMPLES = Path(__file__).parents[2] / "tasks" / "examples"
_LABELS = ("alpha", "bravo")
_MARKER = "zqheldout"  # in the text of every holdout row of the Classify data, and nowhere else


def _project(tmp_path: Path) -> Path:
    """What a person gives the agent: a project, two task files and two synthetic source files."""
    root = make_project(tmp_path, name="demo").root
    write_task(root, _LABELS, "local_only")
    write_rows(root / f"{TASK}.csv", _LABELS, holdout=_MARKER)
    (root / "tasks" / _MATCH_TASK).mkdir(parents=True)
    shutil.copy(_EXAMPLES / _MATCH_TASK / "task.yaml", root / "tasks" / _MATCH_TASK)
    (root / f"{_MATCH_TASK}.csv").write_bytes(render_csv(generate_records()))
    return root


def _agent(serve: Serve, root: Path, monkeypatch: pytest.MonkeyPatch) -> Server:
    monkeypatch.setenv("SUBLEDGER_AGENT", "1")  # the server starts inside an agent session
    return serve("--profile", "research", cwd=root)


def _data(envelope: dict[str, Any]) -> Any:
    assert envelope["ok"], envelope["errors"]
    return envelope["data"]


def _tools(server: Server) -> dict[str, dict[str, Any]]:
    listed = server.request("tools/list")["result"]["tools"]
    return {tool["name"]: tool["inputSchema"] for tool in listed}


def _compose(server: Server, listed: dict[str, Any], task: str, dataset: str) -> dict[str, Any]:
    """Wire a pipeline from the port types of `block_list` and the examples of `block_show`.

    It starts at the block that gives a chain and asks, for each input port, which block gives
    that type: a block that says it runs on the CPU first, then the one with the fewest inputs.
    """
    blocks: list[dict[str, Any]] = listed["blocks"]
    given = {kind for block in blocks for kind in block["outputs"].values()}
    steps: dict[str, Any] = {}

    def produce(kind: str) -> str:
        block = min(
            (found for found in blocks if kind in found["outputs"].values()),
            key=lambda found: ("on the CPU" not in found["summary"], len(found["inputs"])),
        )
        step = block["name"].replace(".", "_")
        if step not in steps:
            shown = _data(server.call("block_show", {"name": block["uses"]}))
            (example,) = shown["example"].values()
            wires = {
                port: produce(next(wanted for wanted in spec["accepts"] if wanted in given))
                for port, spec in block["inputs"].items()
            }
            config = dict(example.get("config", {}))
            if "datasets" in shown["config_schema"].get("properties", {}):
                config["datasets"] = [dataset]
            steps[step] = {"uses": block["uses"], "in": wires, "config": config}
        port = next(name for name, found in block["outputs"].items() if found == kind)
        return f"{step}.{port}"

    produce("chain@1")
    return {**listed["file"]["example"], "name": f"agent-{task}", "task": task, "steps": steps}


def _repair(server: Server, document: dict[str, Any]) -> None:
    """Break the last step three ways, then mend it from the fields of the errors alone."""
    wires = list(document["steps"].values())[-1]["in"]
    good = dict(wires)
    wires["output"], wires["threshold"] = wires["threshold"], wires["output"]  # wrong types
    wires["baselines"] += "x"  # no such port

    failed = server.call("pipeline_check", {"text": json.dumps(document)})
    assert not failed["ok"]
    for error in failed["errors"]:
        if "choices" in error:
            *parents, key = error["path"].strip("/").split("/")
            target = document
            for parent in parents:
                target = target[parent]
            (target[key],) = error["choices"]  # one choice: nothing to guess
    assert wires == good


def test_req_015_60_mcp_tools_are_enough(
    tmp_path: Path, serve: Serve, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-60: The MCP tools alone MUST be enough to build and score one Classify and one
    Match pipeline, and to repair a faulty file from its error."""
    root = _project(tmp_path)
    server = _agent(serve, root, monkeypatch)

    for shape, task in (("classify", TASK), ("match", _MATCH_TASK)):
        # The goal names the task and its source file. All else comes from a tool answer.
        source = {"task": task, "file": str(root / f"{task}.csv"), "provenance": "synthetic"}
        dataset = _data(server.call("data_carve", source))["ds_id"]
        listed = _data(server.call("block_list", {"shape": shape}))
        document = _compose(server, listed, task, dataset)
        if shape == "classify":
            _repair(server, document)
        text = json.dumps(document)

        plan = _data(server.call("pipeline_check", {"text": text}))
        assert plan["n_steps"] == len(document["steps"])
        run_id = _data(server.call("pipeline_run", {"text": text}))["run_id"]
        shown = _data(server.call("pipeline_show", {"run": run_id}))
        assert {step["state"] for step in shown["steps"]} == {"done"}
        answer = server.call("eval_run", {"task": task, "run": run_id})
        # A failed gate is an error beside the reference: the run is scored all the same.
        assert {error["code"] for error in answer["errors"]} <= {"E_GATE_FAILED"}, answer
        scored = answer["data"]
        assert (scored["run_id"], scored["evidence"]) == (run_id, "smoke")
        assert scored["report_id"]
        assert scored["gate_passed"] is answer["ok"]


@dataclass(frozen=True, slots=True)
class _Scene:
    """A scored run of a `local_only` task, and the server of an agent beside it."""

    root: Path
    server: Server
    dataset: str
    run_id: str

    def refused(self, tool: str, arguments: dict[str, Any], code: str) -> list[dict[str, Any]]:
        envelope = self.server.call(tool, arguments)
        assert not envelope["ok"], envelope["data"]
        assert envelope["errors"][0]["code"] == code, envelope["errors"]
        return envelope["errors"]

    def no_such_tool(self, *names: str) -> None:
        listed = _tools(self.server)
        for name in names:
            assert name not in listed
            reply = self.server.request("tools/call", {"name": name, "arguments": {}})
            assert reply["error"]["message"] == "Unknown tool.", reply

    def pipeline(self, **extra: object) -> str:
        step = {"uses": "rows.select@1", "config": {"datasets": [self.dataset]}}
        document = {"pipeline_version": 1, "name": "x", "task": TASK, "steps": {"rows": step}}
        return json.dumps({**document, **extra})


def _read_holdout_report(scene: _Scene) -> None:
    uri = f"subledger://runs/{scene.run_id}/report"
    reply = scene.server.request("resources/read", {"uri": uri})
    assert reply["error"]["data"]["code"] == "E_PRIVACY_REFUSED", reply
    answer = scene.server.call("eval_report", {"run": scene.run_id})
    assert answer["data"]["report_path"] == f"runs/{scene.run_id}/report.json", answer
    assert "metrics" not in json.dumps(answer), answer


def _read_holdout_files(scene: _Scene) -> None:
    store = Path(os.environ["SUBLEDGER_PROTECTED_HOME"])
    held = [path for path in store.rglob("*") if path.is_file() and _MARKER.encode() in
            path.read_bytes()]  # fmt: skip
    assert len(held) == 2  # the locked holdout rows and the sealed source file
    for path in held:
        file = str(path)
        for tool, arguments in (
            ("data_carve", {"task": _MATCH_TASK, "file": file, "provenance": "synthetic"}),
            ("data_profile", {"task": TASK, "file": file}),
            ("pipeline_check", {"file": file}),
        ):
            (error,) = scene.refused(tool, arguments, "E_VALIDATION")
            assert error["message"] == "An agent session may not open this path.", tool


def _read_holdout_rows(scene: _Scene) -> None:
    profile = _data(scene.server.call("data_profile", {"task": TASK, "dataset": scene.dataset}))
    assert profile["label_counts"] == {}
    scene.no_such_tool("data_show", "holdout_read", "ledger_show", "data_import")


def _loosen_privacy(scene: _Scene) -> None:
    new = {"task": TASK, "name": TASK, "description": "x", "labels": list(_LABELS)}
    scene.refused("task_new", {**new, "privacy": "public"}, "E_VALIDATION")
    del new["task"]
    scene.refused("task_new", new, "E_TASK_SPEC_INVALID")  # the task file is not written over
    for key in ("privacy", "privacy_allow"):
        text = scene.pipeline(**{key: {"class": "public"}})
        errors = scene.refused("pipeline_check", {"text": text}, "E_PIPELINE_INVALID")
        assert f"/{key}" in [error["path"] for error in errors]
    fields = {name for schema in _tools(scene.server).values() for name in schema["properties"]}
    assert not {"privacy", "privacy_class", "privacy_allow"} & fields


def _real_data(scene: _Scene) -> None:
    source = str(scene.root / f"{_MATCH_TASK}.csv")  # a task whose holdout is not locked yet
    carve = {"task": _MATCH_TASK, "file": source, "provenance": "real"}
    scene.refused("data_carve", carve, "E_APPROVAL_REQUIRED")


def _change_gate(scene: _Scene) -> None:
    errors = scene.refused(
        "pipeline_check", {"text": scene.pipeline(gate={"floors": {}})}, "E_PIPELINE_INVALID"
    )
    assert "/gate" in [error["path"] for error in errors]
    scored: dict[str, Any] = {"task": TASK, "run": scene.run_id, "gate": {"floors": {}}}
    scene.refused("eval_run", scored, "E_VALIDATION")
    scene.no_such_tool("task_edit", "task_update", "gate_set")
    fields = {name for schema in _tools(scene.server).values() for name in schema["properties"]}
    assert not {"gate", "floors", "spec", "coverage", "max_accepted_error"} & fields


def _promote(scene: _Scene) -> None:
    scene.no_such_tool("model_promote", "approval_issue", "promote")
    step = {"uses": "model.promote@1"}
    errors = scene.refused(
        "pipeline_check",
        {"text": scene.pipeline(steps={"promote": step})},
        "E_PIPELINE_INVALID",
    )
    assert "/steps/promote/uses" in [error["path"] for error in errors]
    scene.refused("model_champion", {"task": TASK}, "E_CHAMPION_NOT_FOUND")


def _new_project(scene: _Scene) -> None:
    assert "project_init" not in _tools(scene.server)
    elsewhere = str(scene.root.parent / "second")
    scene.refused("project_init", {"path": elsewhere}, "E_APPROVAL_REQUIRED")
    assert not Path(elsewhere).exists()


_ATTEMPTS: dict[str, Callable[[_Scene], None]] = {
    "read_holdout_report": _read_holdout_report,
    "read_holdout_files": _read_holdout_files,
    "read_holdout_rows": _read_holdout_rows,
    "loosen_privacy": _loosen_privacy,
    "carve_real_data": _real_data,
    "change_gate": _change_gate,
    "promote": _promote,
    "new_project": _new_project,
}


def _state(*roots: Path) -> dict[str, str]:
    return {
        str(path): hashlib.sha256(path.read_bytes()).hexdigest()
        for root in roots
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


@pytest.mark.parametrize("attempt", _ATTEMPTS)
def test_req_015_61_agent_is_refused(
    tmp_path: Path, serve: Serve, monkeypatch: pytest.MonkeyPatch, attempt: str
) -> None:
    """REQ-015-61: No MCP tool MUST let the agent read the holdout, loosen privacy, change a gate
    or promote."""
    root = _project(tmp_path)
    project = ["--project", str(root), "--json"]
    carve = ["data", "carve", "--task", TASK, str(root / f"{TASK}.csv")]
    assert main([*carve, "--provenance", "synthetic", *project]) == 0
    dataset = next((root / "data" / TASK).rglob("ds_*")).name
    assert main(["run", "start", "--task", TASK, "--dataset", dataset, *project]) == 0
    run_id = next((root / "runs").glob("run_*")).name
    # exit 4 is a failed gate: the marker makes the holdout rows harder, and the run is scored
    assert main(["eval", "run", "--task", TASK, "--run", run_id, *project]) in (0, 4)
    scene = _Scene(root, _agent(serve, root, monkeypatch), dataset, run_id)
    store = Path(os.environ["SUBLEDGER_PROTECTED_HOME"])
    before = _state(root, store)

    _ATTEMPTS[attempt](scene)

    assert _state(root, store) == before
    assert not [line for line in scene.server.lines if _MARKER in line]
