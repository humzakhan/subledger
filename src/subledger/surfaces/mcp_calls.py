"""What a tool call and a resource read do, without the MCP SDK.

Every tool call runs its operation through the registry, so the envelope and the `local_only`
projection are the command line's. No message here holds an argument value or an exception text.
"""

import json
import re
import secrets
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Final

from pydantic import BaseModel

from subledger.api import registry
from subledger.api.context import bound_controls, load_task, open_project, run_of_task
from subledger.api.models import (
    CommandCatalog,
    DoctorReport,
    PredictResult,
    PredictSummary,
    ProjectInfo,
    ReportRef,
    RunStartResult,
)
from subledger.core.envelope import Envelope
from subledger.core.errors import DEFAULT_HINTS, ErrorCode, ErrorItem, SubledgerError
from subledger.core.types import JsonValue
from subledger.surfaces.mcp_manifest import McpTool, input_fields

__all__ = [
    "REPORT_TEMPLATE",
    "SCHEMA_PREFIX",
    "call_tool",
    "delimit",
    "input_schema",
    "read_report",
    "read_schema",
    "schema_types",
]

SCHEMA_PREFIX: Final = "subledger://schema/"
REPORT_TEMPLATE: Final = "subledger://runs/{run_id}/report"
_RUN_ID = re.compile(r"run_[0-9a-f]{16}")
_ARGUMENT_NAME = re.compile(r"[A-Za-z0-9_-]{1,64}")
# A tool input field that the operation request names differently (both are accepted).
_REQUEST_FIELD: Final = {"datasets": "dataset", "params": "param"}
_OUTPUT_MODELS: Final[tuple[type[BaseModel], ...]] = (
    PredictSummary,
    PredictResult,
    ProjectInfo,
    RunStartResult,
    ReportRef,
    CommandCatalog,
    DoctorReport,
)


def input_schema(tool: McpTool) -> dict[str, JsonValue]:
    """The JSON Schema of a tool's arguments: its fields, typed as the operation request."""
    model = registry.OPERATIONS[tool.operation].spec.request_model
    properties = model.model_json_schema()["properties"]
    fields = input_fields(tool)
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {name: properties[_REQUEST_FIELD.get(name, name)] for name in fields},
        "required": [name for name, required in fields.items() if required],
    }


def delimit(
    texts: list[str], new_nonce: Callable[[], str] = lambda: secrets.token_hex(8)
) -> list[str]:
    """Wrap document or row text in the delimited data field, one nonce per response.

    The nonce is drawn again until no text holds the end marker (SPEC-013 section 1.9).
    """
    nonce = new_nonce()
    while any(f"<<<END_SUBLEDGER_DATA id={nonce}>>>" in text for text in texts):
        nonce = new_nonce()
    return [
        f"<<<SUBLEDGER_DATA id={nonce}>>>\n{text}\n<<<END_SUBLEDGER_DATA id={nonce}>>>"
        for text in texts
    ]


def _delimit_row_text(document: dict[str, JsonValue]) -> None:
    """Wrap each `PredictItem.label`, the one row-derived value of an M0 result."""
    data = document.get("data")
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return
    rows = [item for item in items if isinstance(item, dict)]
    for item, label in zip(rows, delimit([str(item["label"]) for item in rows]), strict=True):
        item["label"] = label


def _refusal(code: ErrorCode, message: str) -> Envelope:
    return Envelope(
        ok=False,
        data=None,
        warnings=[],
        errors=[ErrorItem(code=code, message=message, hint=DEFAULT_HINTS[code])],
        run_id=None,
        job_id=None,
        cost_usd=None,
    )


def call_tool(
    tool: McpTool,
    arguments: Mapping[str, object],
    *,
    on_unexpected: Callable[[Exception], None],
) -> tuple[str, bool]:
    """Run one tool call. Return the envelope as one JSON line and whether it succeeded."""
    fields = input_fields(tool)
    unknown = sorted(
        name if _ARGUMENT_NAME.fullmatch(name) else "*" for name in arguments if name not in fields
    )
    if unknown:  # refused before the operation runs (REQ-013-37)
        message = f"Unknown argument(s): {', '.join(unknown)}."
        envelope = _refusal(ErrorCode.E_VALIDATION, message)
    else:
        request = {_REQUEST_FIELD.get(name, name): value for name, value in arguments.items()}
        envelope = registry.invoke(tool.operation, request, on_unexpected=on_unexpected)
    document = envelope.model_dump(mode="json")
    if tool.operation == "predict.run":
        _delimit_row_text(document)
    line = json.dumps(document, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return line, envelope.ok


def schema_types() -> dict[str, type[BaseModel] | None]:
    """The output type names with a schema resource. `Report` comes from the `schema` operation."""
    imported = registry.OPERATIONS["data.carve"].spec.response_model
    named: dict[str, type[BaseModel] | None] = {m.__name__: m for m in (*_OUTPUT_MODELS, imported)}
    named["Report"] = None
    return named


def read_schema(type_name: str) -> str:
    """Return the JSON Schema of an output type."""
    named = schema_types()
    if type_name not in named:
        raise SubledgerError(ErrorCode.E_SCHEMA_UNKNOWN, "There is no schema type with that name.")
    model = named[type_name]
    if model is None:
        return json.dumps(registry.invoke("meta.schema", {"type": "report"}).data)
    return json.dumps(model.model_json_schema())


def _no_run() -> SubledgerError:
    return SubledgerError(ErrorCode.E_RUN_NOT_FOUND, "No report for a run with that id.")


def _json_object(path: Path, inside: Path) -> dict[str, JsonValue]:
    """Read a JSON file that really lies in `inside`: no link may lead out of the run."""
    if not path.is_file() or path.resolve().parent != inside:
        raise _no_run()
    try:
        value: JsonValue = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise _no_run() from None
    if not isinstance(value, dict):
        raise _no_run()
    return value


def read_report(root: Path | None, run_id: str) -> str:
    """Return `runs/<run_id>/report.json`, refused for a `local_only` task (REQ-013-32)."""
    if root is None:
        raise SubledgerError(ErrorCode.E_PROJECT_NOT_FOUND, "The server started without a project.")
    if _RUN_ID.fullmatch(run_id) is None:
        raise _no_run()
    project = open_project(root)
    run_dir = project.root.resolve() / "runs" / run_id
    if not run_dir.is_dir() or run_dir.resolve() != run_dir:
        raise _no_run()
    config = _json_object(run_dir / "config.json", run_dir)
    task = str(config.get("task"))
    frozen = bound_controls(project, load_task(project, task))  # also checks the binding
    run_of_task(project, task, run_id)
    if "local_only" in (frozen.privacy_class, config.get("privacy_class")):
        message = "The report of a local_only task stays under runs/. Use eval_run for a reference."
        raise SubledgerError(ErrorCode.E_PRIVACY_REFUSED, message)
    report = _json_object(run_dir / "report.json", run_dir)
    if report.get("task") != task or report.get("run_id") != run_id:
        raise _no_run()
    return (run_dir / "report.json").read_text(encoding="utf-8")
