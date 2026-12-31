"""The MCP tool manifest (SPEC-013 section 1.9)."""

import subprocess
import sys

from subledger.api.registry import COMMANDS, OPERATIONS
from subledger.surfaces.mcp_calls import input_schema
from subledger.surfaces.mcp_manifest import (
    EXCLUDED_OPERATIONS,
    FORBIDDEN_WORDS,
    TOOLS,
    input_fields,
)

# The M0 table of SPEC-013 section 1.9: tool, profile, operation, CLI path, input fields.
_TABLE = [
    ("submit_correction", "use", "data.correct", "data correct", "task row_id correct_output"),
    ("predict", "use", "predict.run", "predict run", "task run? input? file? project?"),
    ("project_init", "research", "project.init", "project init", "path name?"),
    (
        "data_carve",
        "research",
        "data.carve",
        "data carve",
        "task file? provenance mapping_file? resume? project?",
    ),
    (
        "data_profile",
        "research",
        "data.profile",
        "data profile",
        "task dataset? file? mapping_file? project?",
    ),
    (
        "task_new",
        "research",
        "task.new",
        "task new",
        "recipe? name? description? labels? project?",
    ),
    ("task_plan", "research", "task.plan", "task plan", "task family? project?"),
    (
        "task_run",
        "research",
        "run.start",
        "run start",
        "task datasets backend? seed? rung? params? lookup_first? blend_rung? blend_backend? "
        "blend_params? blend_percent? project?",
    ),
    ("task_batch", "research", "run.batch", "run batch", "task datasets file project?"),
    ("eval_report", "research", "eval.report", "eval report", "run project?"),
    (
        "replay_run",
        "research",
        "replay.run",
        "replay run",
        "task datasets file windows? tune_months? min_test? confirm_months? reference? resume? "
        "keep_heads? project?",
    ),
    ("replay_show", "research", "replay.show", "replay show", "run project?"),
    (
        "improve_diagnose",
        "research",
        "improve.diagnose",
        "improve diagnose",
        "task run entry? project?",
    ),
    ("eval_run", "research", "eval.run", "eval run", "task run project?"),
    ("model_champion", "research", "model.champion", "model champion", "task project?"),
    ("job_status", "research", "job.status", "job status", "job project?"),
    ("job_wait", "research", "job.wait", "job wait", "job timeout_s? project?"),
    ("job_events", "research", "job.events", "job events", "job since? project?"),
    ("job_cancel", "research", "job.cancel", "job cancel", "job project?"),
    ("job_list", "research", "job.list", "job list", "run? project?"),
    ("model_list", "research", "model.list", "model list", "all? project?"),
    ("model_fetch", "research", "model.fetch", "model fetch", "id project?"),
    ("hardware_show", "research", "hardware.show", "hardware show", "project?"),
    ("preset_list", "research", "preset.list", "preset list", "project?"),
    ("block_list", "research", "block.list", "block list", "shape? accepts? gives? project?"),
    ("block_show", "research", "block.show", "block show", "name project?"),
    ("pipeline_check", "research", "pipeline.check", "pipeline check", "file? text? project?"),
    (
        "pipeline_run",
        "research",
        "pipeline.run",
        "pipeline run",
        "file? text? plan_hash? background? project?",
    ),
    ("pipeline_show", "research", "pipeline.show", "pipeline show", "run project?"),
    ("pipeline_cancel", "research", "pipeline.cancel", "pipeline cancel", "run project?"),
    ("commands", "research", "meta.commands", "commands", ""),
    ("schema", "research", "meta.schema", "schema", "type"),
    ("doctor", "research", "meta.doctor", "doctor", "project?"),
]

_NO_MCP = """
import sys
import subledger.surfaces.mcp_manifest

loaded = [name for name in sys.modules if name.split(".")[0] in ("mcp", "mcp_types")]
assert not loaded, loaded
"""


def test_req_013_25_tool_list_and_profiles() -> None:
    """REQ-013-25: `TOOLS` in `mcp_manifest.py` MUST hold exactly one tool for each operation in
    `OPERATIONS` except those in the excluded list of section 1.9, with the names, operations,
    CLI paths, inputs and profiles of the M0 table there, and the `project_init` tool MUST NOT
    accept `budget_usd`, `eval_quota` or `min_cell_size`."""
    assert sorted(t.operation for t in TOOLS) == sorted(set(OPERATIONS) - EXCLUDED_OPERATIONS)
    listed = [
        (
            tool.name,
            tool.profile,
            tool.operation,
            " ".join(tool.cli_path),
            " ".join(n if required else f"{n}?" for n, required in input_fields(tool).items()),
        )
        for tool in TOOLS
    ]
    assert listed == _TABLE
    init = next(tool for tool in TOOLS if tool.name == "project_init")
    schema = input_schema(init)
    assert schema["additionalProperties"] is False
    properties = schema["properties"]
    assert isinstance(properties, dict)
    assert set(properties) == {"path", "name"}


def test_req_013_26_forbidden_words_and_operations() -> None:
    """REQ-013-26: Tool names and input field names in `TOOLS` MUST NOT contain a word in
    `FORBIDDEN_WORDS`, and tools MUST NOT map to `approval.issue`, `model.promote`,
    `ledger.show`, or any operation that returns holdout rows."""
    names = [tool.name for tool in TOOLS]
    names += [field for tool in TOOLS for field in input_fields(tool)]
    assert [(n, w) for n in names for w in FORBIDDEN_WORDS if w in n.lower()] == []
    assert {
        "approval.issue",
        "model.promote",
        "ledger.show",
        "data.import",
        "data.readiness",
        "eval.compare",
    } == EXCLUDED_OPERATIONS
    assert not {tool.operation for tool in TOOLS} & EXCLUDED_OPERATIONS


def test_req_013_27_tools_map_to_cli_paths() -> None:
    """REQ-013-27: Every tool whose operation exists in `OPERATIONS` MUST have the same
    `cli_path` as a command in `COMMANDS` with that operation, and that command's `mcp_tool`
    MUST equal the tool's name and MUST be null for a command with no tool."""
    tools = {tool.operation: tool for tool in TOOLS if tool.operation in OPERATIONS}
    for operation, tool in tools.items():
        commands = [c for c in COMMANDS if c.operation == operation]
        assert [(c.path, c.mcp_tool) for c in commands] == [(tool.cli_path, tool.name)]
    assert [c.mcp_tool for c in COMMANDS if c.operation not in tools] == [
        None for c in COMMANDS if c.operation not in tools
    ]


def test_req_013_28_no_mcp_import() -> None:
    """REQ-013-28: `mcp_manifest.py` MUST NOT import the `mcp` package."""
    done = subprocess.run([sys.executable, "-c", _NO_MCP], capture_output=True, check=False)
    assert done.returncode == 0, done.stderr


def test_req_013_41_m1_tool_set() -> None:
    """REQ-013-41: `TOOLS` MUST hold the M0 tools plus the tools of section 1.11; `model.promote`,
    `approval.issue`, `ledger.show` and `data.import` MUST have none; REQ-013-26 and REQ-013-31
    MUST hold for the new tools."""
    named = {tool.name for tool in TOOLS}
    assert named == {row[0] for row in _TABLE}
    assert {"task_new", "task_plan", "eval_report", "preset_list", "submit_correction"} <= named
    assert not {tool.operation for tool in TOOLS} & EXCLUDED_OPERATIONS
    for tool in TOOLS:
        schema = input_schema(tool)
        assert schema["additionalProperties"] is False, tool.name
