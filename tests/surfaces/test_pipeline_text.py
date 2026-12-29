"""A pipeline sent as text through MCP. All data is synthetic."""

import json
from collections.abc import Callable
from typing import Any

from subledger.surfaces.mcp_calls import call_tool
from subledger.surfaces.mcp_manifest import TOOLS
from tests.pipelines.conftest import LockedProject, cli, document, locked, write_pipeline

__all__ = ["cli", "locked"]


def _unexpected(err: Exception) -> None:
    raise err


def _call(name: str, arguments: dict[str, object]) -> Any:
    [tool] = [tool for tool in TOOLS if tool.name == name]
    line, _ = call_tool(tool, arguments, on_unexpected=_unexpected)
    return json.loads(line)


def test_req_015_34_text_equals_file(locked: Callable[..., LockedProject]) -> None:
    """REQ-015-34: `pipeline.check` and `pipeline.run` MUST take a pipeline as text through MCP,
    MUST give the plan hash of the equal file, and MUST refuse both or neither with
    `E_VALIDATION`."""
    project = locked()
    path = write_pipeline(project.root, document(project.dataset_id))
    text = path.read_text("utf-8")
    base: dict[str, object] = {"project": str(project.root)}

    from_file = _call("pipeline_check", {**base, "file": str(path)})["data"]
    from_text = _call("pipeline_check", {**base, "text": text})["data"]
    assert from_text["plan_hash"] == from_file["plan_hash"]

    both = {**base, "file": str(path), "text": text}
    too_long = {**base, "text": text + "#" * 1_048_576}
    for name in ("pipeline_check", "pipeline_run"):
        for arguments in (both, base, too_long):
            [error] = _call(name, arguments)["errors"]
            assert error["code"] == "E_VALIDATION"

    ran = _call("pipeline_run", {**base, "text": text, "plan_hash": from_file["plan_hash"]})
    assert ran["errors"] == [], ran


def test_req_015_34_a_hostile_text_is_bounded(locked: Callable[..., LockedProject]) -> None:
    """REQ-015-34: a pipeline sent as text or as a file is refused without unbounded work: the
    nesting depth and the number of returned faults have limits."""
    project = locked()
    base: dict[str, object] = {"project": str(project.root)}
    deep = "steps: " + "[" * 20_000
    wide = "schema_version: 1\n" + "".join(f"k{index}: 1\n" for index in range(400))
    path = project.root / "hostile.yaml"

    for text, faults in ((deep, 1), (wide, 50)):
        path.write_text(text, "utf-8")
        for source in ({"text": text}, {"file": str(path)}):
            errors = _call("pipeline_check", {**base, **source})["errors"]
            assert len(errors) == faults
            assert {error["code"] for error in errors} == {"E_PIPELINE_INVALID"}
