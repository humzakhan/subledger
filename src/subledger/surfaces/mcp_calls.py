"""What a tool call and a resource read do, without the MCP SDK.

Every tool call runs its operation through the registry, so the envelope and the `local_only`
projection are the command line's. No message here holds an argument value or an exception text.
"""

import json
import re
import secrets
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import Final

from subledger.api import registry
from subledger.api.context import bound_controls, load_task, open_project, run_of_task
from subledger.core.envelope import Envelope
from subledger.core.errors import DEFAULT_HINTS, ErrorCode, ErrorItem, SubledgerError
from subledger.core.privacy import PrivacyClass, run_policy
from subledger.core.types import JsonValue
from subledger.surfaces.mcp_manifest import (
    REFUSED_UNDER_GUARD,
    TOOLS,
    McpTool,
    input_fields,
)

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
_REQUEST_FIELD: Final = {
    "datasets": "dataset",
    "labels": "label",
    "params": "param",
    "blend_params": "blend_param",
}
_WORD_START = re.compile(r"(?<!^)(?=[A-Z])")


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


def _strings(value: JsonValue) -> Iterator[str]:
    """Every text value in `value`, in order. A key is a field name and is not one."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)


def _with_strings(value: JsonValue, texts: Iterator[str]) -> JsonValue:
    """`value` with each text replaced by the next of `texts`, in the order of `_strings`."""
    if isinstance(value, str):
        return next(texts)
    if isinstance(value, list):
        return [_with_strings(item, texts) for item in value]
    if isinstance(value, dict):
        return {key: _with_strings(item, texts) for key, item in value.items()}
    return value


def _delimit_row_text(document: dict[str, JsonValue]) -> None:
    """Wrap every text of the items of a prediction, all of it from a row (REQ-015-55).

    That is the `label` of a Classify item, and the `case_id` and record IDs of a Match item.
    All text is wrapped, so that a field added later cannot be missed. One nonce serves the
    whole response.
    """
    data = document.get("data")
    if not isinstance(data, dict) or "items" not in data:
        return
    items = data["items"]
    data["items"] = _with_strings(items, iter(delimit(list(_strings(items)))))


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
    guarded: bool = False,
) -> tuple[str, bool]:
    """Run one tool call. Return the envelope as one JSON line and whether it succeeded."""
    fields = input_fields(tool)
    unknown = sorted(
        name if _ARGUMENT_NAME.fullmatch(name) else "*" for name in arguments if name not in fields
    )
    if guarded and tool.name in REFUSED_UNDER_GUARD:  # REQ-013-45
        message = "An agent session cannot create a project. A person runs `project init`."
        envelope = _refusal(ErrorCode.E_APPROVAL_REQUIRED, message)
    elif unknown:  # refused before the operation runs (REQ-013-37)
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


def schema_types() -> list[str]:
    """The output type names with a schema resource: those of the tools in `TOOLS`."""
    names = (name for tool in TOOLS for name in tool.output_type.split(" | "))
    return list(dict.fromkeys(name for name in names if name.isidentifier()))


def read_schema(type_name: str) -> str:
    """Return the JSON Schema of an output type, as the `schema` operation serves it."""
    if type_name not in schema_types():
        raise SubledgerError(ErrorCode.E_SCHEMA_UNKNOWN, "There is no schema type with that name.")
    kebab = _WORD_START.sub("-", type_name).lower()
    return json.dumps(registry.invoke("meta.schema", {"type": kebab}).data)


def _no_run() -> SubledgerError:
    return SubledgerError(ErrorCode.E_RUN_NOT_FOUND, "No report for a run with that id.")


def _json_object(path: Path, inside: Path) -> tuple[str, dict[str, JsonValue]]:
    """Read a JSON file that really lies in `inside`, and return its text and object.

    No link may lead out of the run.
    """
    if not path.is_file() or path.resolve().parent != inside:
        raise _no_run()
    try:
        text = path.read_text(encoding="utf-8")
        value: JsonValue = json.loads(text)
    except (OSError, ValueError):
        raise _no_run() from None
    if not isinstance(value, dict):
        raise _no_run()
    return text, value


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
    _, config = _json_object(run_dir / "config.json", run_dir)
    task = str(config.get("task"))
    spec = load_task(project, task)
    bound_controls(project, spec)  # also checks the binding
    run_of_task(project, task, run_id)
    if run_policy(spec.privacy, config, run_dir).privacy_class is PrivacyClass.LOCAL_ONLY:
        message = "The report of a local_only task stays under runs/. Use eval_run for a reference."
        raise SubledgerError(ErrorCode.E_PRIVACY_REFUSED, message)
    text, report = _json_object(run_dir / "report.json", run_dir)
    if report.get("task") != task or report.get("run_id") != run_id:
        raise _no_run()
    return text
