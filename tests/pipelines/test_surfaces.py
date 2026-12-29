"""`pipeline check` and `pipeline run` on both surfaces. All data is synthetic."""

import json
from collections.abc import Callable

import pytest

from subledger.backends.conformance import WORKER_GROUP
from subledger.surfaces.mcp_calls import call_tool
from subledger.surfaces.mcp_manifest import TOOLS
from tests.pipelines.conftest import LockedProject, document, write_pipeline

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

_ROW_TEXT = (" memo", "birch", "cedar")  # text of the synthetic rows


def _unexpected(err: Exception) -> None:
    raise err


def test_req_015_08_cli_and_mcp(locked: Callable[..., LockedProject]) -> None:
    """REQ-015-08: both surfaces; `local_only` output holds counts and IDs only."""
    project = locked(privacy_class="local_only")
    path = write_pipeline(project.root, document(project.dataset_id))
    arguments = {"file": str(path), "project": str(project.root)}
    tools = {tool.name: tool for tool in TOOLS}

    checked = project.run("pipeline", "check", "--file", str(path))
    assert checked.code == 0, checked.stdout
    line, ok = call_tool(tools["pipeline_check"], arguments, on_unexpected=_unexpected)
    assert ok
    assert json.loads(line)["data"] == checked.envelope["data"]
    assert checked.envelope["data"]["n_steps"] == 6
    assert not (project.root / "runs").exists() or not list(project.root.glob("runs/run_*"))

    ran = project.run("pipeline", "run", "--file", str(path))
    assert ran.code == 0, ran.stdout
    line, ok = call_tool(tools["pipeline_run"], arguments, on_unexpected=_unexpected)
    assert ok, line
    assert json.loads(line)["data"]["dataset_hash"] == ran.envelope["data"]["dataset_hash"]
    for output in (checked.stdout, ran.stdout, ran.stderr, line):
        assert not [word for word in _ROW_TEXT if word in output]
    assert tools["pipeline_run"].profile == tools["pipeline_check"].profile == "research"
