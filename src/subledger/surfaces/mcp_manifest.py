"""The MCP tools (SPEC-013 section 1.9). This is data: it does not import the MCP SDK."""

from typing import Final, Literal

from pydantic import BaseModel, ConfigDict

__all__ = ["EXCLUDED_OPERATIONS", "FORBIDDEN_WORDS", "TOOLS", "McpTool", "input_fields"]

EXCLUDED_OPERATIONS: Final = frozenset({"model.promote", "approval.issue", "ledger.show"})
FORBIDDEN_WORDS: Final = (
    "holdout",
    "promote",
    "promotion",
    "approval",
    "approve",
    "token",
    "budget",
    "ledger",
    "secret",
)


class McpTool(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    profile: Literal["use", "research"]
    operation: str  # key in OPERATIONS
    cli_path: list[str]
    input_type: str  # the input fields, `?` marks an optional one
    output_type: str
    milestone: str
    description: str  # static: never document or project data


def input_fields(tool: McpTool) -> dict[str, bool]:
    """Return each input field of a tool and whether it is required."""
    entries = [entry.strip() for entry in tool.input_type.strip("{}").split(",")]
    return {entry.removesuffix("?"): not entry.endswith("?") for entry in entries if entry}


def _tool(  # noqa: PLR0913, PLR0917 - one parameter per column of the SPEC-013 1.9 table
    name: str,
    operation: str,
    cli_path: str,
    input_type: str,
    output_type: str,
    description: str,
    *,
    profile: Literal["use", "research"] = "research",
) -> McpTool:
    return McpTool(
        name=name,
        profile=profile,
        operation=operation,
        cli_path=cli_path.split(),
        input_type=input_type,
        output_type=output_type,
        milestone="M0",
        description=description,
    )


TOOLS: Final[tuple[McpTool, ...]] = (
    _tool(
        "predict",
        "predict.run",
        "predict run",
        "{task, run, input?, file?, project?}",
        "PredictSummary | PredictResult",
        "Predict with a trained run. Give exactly one of input (JSON text) and file. "
        "For a local_only task the result holds counts and a reference, no labels.",
        profile="use",
    ),
    _tool(
        "project_init",
        "project.init",
        "project init",
        "{path, name?}",
        "ProjectInfo",
        "Create a project directory. Then add tasks/<task>/task.yaml.",
    ),
    _tool(
        "data_carve",
        "data.carve",
        "data carve",
        "{task, file?, provenance, mapping_file?, resume?, project?}",
        "ImportResult",
        "Import the first labelled file of a task and lock its test split. "
        "Real data must be carved by a person on the command line.",
    ),
    _tool(
        "task_run",
        "run.start",
        "run start",
        "{task, datasets, backend?, seed?, params?, project?}",
        "RunStartResult",
        "Train the models of a task on one or more datasets. params holds KEY=VALUE strings.",
    ),
    _tool(
        "eval_run",
        "eval.run",
        "eval run",
        "{task, run, project?}",
        "ReportRef | Report",
        "Evaluate a run. For a local_only task the result is a reference to the report.",
    ),
    _tool(
        "commands",
        "meta.commands",
        "commands",
        "{}",
        "CommandCatalog",
        "List every command line command with its arguments, output type and exit codes.",
    ),
    _tool(
        "schema",
        "meta.schema",
        "schema",
        "{type}",
        "JSON Schema object",
        "Return the JSON Schema of a named type.",
    ),
    _tool(
        "doctor",
        "meta.doctor",
        "doctor",
        "{project?}",
        "DoctorReport",
        "Check the installation and the project.",
    ),
)
