"""`pipeline check` and `pipeline run` on both surfaces. All data is synthetic."""

import json
import os
from collections.abc import Callable
from pathlib import Path

import pytest

from subledger.api import pipelines as pipelines_module
from subledger.backends.base import BackendProtocol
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


def test_req_015_08_an_agent_session_reads_project_files_only(
    locked: Callable[..., LockedProject], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Under `SUBLEDGER_AGENT`, as under the guard, `--file` gets the checks of `predict run`."""
    project = locked()
    inside = write_pipeline(project.root, document(project.dataset_id))
    outside = write_pipeline(tmp_path, document(project.dataset_id))
    linked = project.root / "linked.yaml"
    os.link(outside, linked)  # a second name of a file outside the project
    monkeypatch.setenv("SUBLEDGER_AGENT", "1")

    assert project.run("pipeline", "check", "--file", str(inside)).code == 0
    for path in (outside, linked):
        for command in ("check", "run"):
            refused = project.run("pipeline", command, "--file", str(path))
            assert refused.error_code == "E_VALIDATION", refused.stdout
    assert not list((project.root / "runs").glob("run_*"))


def test_req_015_08_a_backend_that_sends_data_away_is_refused(
    locked: Callable[..., LockedProject], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A `local_only` task is refused by `pipeline run` itself, before any run is created."""
    project = locked(privacy_class="local_only")
    path = write_pipeline(project.root, document(project.dataset_id))
    real = pipelines_module.load_backend

    def leaving(name: str, *, project_root: Path) -> BackendProtocol:
        backend = real(name, project_root=project_root)
        capabilities = backend.capabilities().model_copy(update={"data_leaves_machine": True})
        monkeypatch.setattr(backend, "capabilities", lambda: capabilities)
        return backend

    monkeypatch.setattr(pipelines_module, "load_backend", leaving)
    result = project.run("pipeline", "run", "--file", str(path))

    assert result.error_code == "E_PRIVACY_REFUSED", result.stdout
    assert not list((project.root / "runs").glob("run_*"))
