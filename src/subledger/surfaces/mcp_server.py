"""The MCP stdio server (SPEC-013 section 1.9). The only module that imports `mcp`.

stdout holds protocol messages only. Library output and log records are dropped, not sent to
stderr: the SDK logs handler errors with their text, which can hold row text. The server writes
to stderr only the class name of an unexpected error.
"""

import asyncio
import logging
import os
import sys
import warnings
from collections.abc import Callable
from contextlib import redirect_stdout
from importlib.metadata import version
from pathlib import Path
from typing import Literal

from mcp import types
from mcp.server.context import ServerRequestContext
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server
from mcp.shared.exceptions import MCPError

from subledger.api.context import open_project
from subledger.core.errors import ErrorItem, OpFailure, SubledgerError
from subledger.surfaces import mcp_calls
from subledger.surfaces.mcp_manifest import REFUSED_UNDER_GUARD, TOOLS

__all__ = ["build_server", "serve"]

type Profile = Literal["use", "research"]
type Context = ServerRequestContext[dict[str, object]]

_REPORT_PREFIX, _REPORT_SUFFIX = mcp_calls.REPORT_TEMPLATE.split("{run_id}")


def _refused(item: ErrorItem) -> MCPError:
    """The protocol error for one operation error: its code and message."""
    message = f"{item.code}: {item.message}"
    return MCPError(code=types.INVALID_PARAMS, message=message, data={"code": str(item.code)})


def _guarded[T](work: Callable[[], T], report: Callable[[str], None]) -> T:
    """Run a handler body. No exception text reaches the client or a log."""
    try:
        return work()
    except MCPError:
        raise
    except SubledgerError as error:
        raise _refused(error.to_item()) from None
    except OpFailure as failure:
        raise _refused(failure.errors[0]) from None
    except Exception as error:  # noqa: BLE001 - re-raised as an error without the text
        report(type(error).__name__)
        raise MCPError(code=types.INTERNAL_ERROR, message="Internal error.") from None


def build_server(
    profile: Profile, report: Callable[[str], None], root: Path | None, *, guarded: bool
) -> Server[dict[str, object]]:
    """Build the server of one profile. `root` is the project of the report resource.

    `guarded` says that the server started in an agent session (REQ-013-45).
    """
    tools = {tool.name: tool for tool in TOOLS if tool.profile == profile}

    async def list_tools(
        context: Context, params: types.PaginatedRequestParams | None
    ) -> types.ListToolsResult:
        def work() -> types.ListToolsResult:
            listed = [
                types.Tool(
                    name=tool.name,
                    description=tool.description,
                    input_schema=mcp_calls.input_schema(tool),
                )
                for tool in tools.values()
                if not (guarded and tool.name in REFUSED_UNDER_GUARD)
            ]
            return types.ListToolsResult(tools=listed)

        return _guarded(work, report)

    async def call_tool(
        context: Context, params: types.CallToolRequestParams
    ) -> types.CallToolResult:
        def work() -> types.CallToolResult:
            tool = tools.get(params.name)
            if tool is None:
                raise MCPError(code=types.INVALID_PARAMS, message="Unknown tool.")
            text, ok = mcp_calls.call_tool(
                tool,
                params.arguments or {},
                on_unexpected=lambda error: report(type(error).__name__),
                guarded=guarded,
            )
            content = types.TextContent(type="text", text=text)
            return types.CallToolResult(content=[content], is_error=not ok)

        return _guarded(work, report)

    async def list_resources(
        context: Context, params: types.PaginatedRequestParams | None
    ) -> types.ListResourcesResult:
        def work() -> types.ListResourcesResult:
            resources = [
                types.Resource(
                    name=name,
                    uri=f"{mcp_calls.SCHEMA_PREFIX}{name}",
                    mime_type="application/schema+json",
                )
                for name in mcp_calls.schema_types()
            ]
            return types.ListResourcesResult(resources=resources)

        return _guarded(work, report)

    async def list_templates(
        context: Context, params: types.PaginatedRequestParams | None
    ) -> types.ListResourceTemplatesResult:
        def work() -> types.ListResourceTemplatesResult:
            template = types.ResourceTemplate(
                name="report",
                uri_template=mcp_calls.REPORT_TEMPLATE,
                mime_type="application/json",
            )
            templates = [template] if profile == "research" else []
            return types.ListResourceTemplatesResult(resource_templates=templates)

        return _guarded(work, report)

    async def read_resource(
        context: Context, params: types.ReadResourceRequestParams
    ) -> types.ReadResourceResult:
        def work() -> types.ReadResourceResult:
            uri = params.uri
            if uri.startswith(mcp_calls.SCHEMA_PREFIX):
                text = mcp_calls.read_schema(uri.removeprefix(mcp_calls.SCHEMA_PREFIX))
                mime_type = "application/schema+json"
            elif (
                profile == "research"
                and uri.startswith(_REPORT_PREFIX)
                and uri.endswith(_REPORT_SUFFIX)
            ):
                run_id = uri.removeprefix(_REPORT_PREFIX).removesuffix(_REPORT_SUFFIX)
                text = mcp_calls.read_report(root, run_id)
                mime_type = "application/json"
            else:
                raise MCPError(code=types.INVALID_PARAMS, message="Unknown resource.")
            content = types.TextResourceContents(uri=uri, mime_type=mime_type, text=text)
            return types.ReadResourceResult(contents=[content])

        return _guarded(work, report)

    server: Server[dict[str, object]] = Server(
        "subledger",
        version=version("subledger"),
        on_list_tools=list_tools,
        on_call_tool=call_tool,
        on_list_resources=list_resources,
        on_list_resource_templates=list_templates,
        on_read_resource=read_resource,
    )
    server.middleware.clear()  # no tracing of requests
    return server


def _silence() -> Callable[[str], None]:
    """Drop library output and log records. Return the one way to write to stderr."""
    real = os.fdopen(os.dup(2), "w", encoding="utf-8")
    sink = Path(os.devnull).open("w", encoding="utf-8")  # noqa: SIM115 - lives as long as fd 2
    os.dup2(sink.fileno(), 2)
    sys.stderr = sink
    logging.disable(logging.CRITICAL)
    warnings.simplefilter("ignore")

    def report(error_class: str) -> None:
        real.write(f"subledger mcp: unexpected {error_class}\n")
        real.flush()

    return report


async def _run(server: Server[dict[str, object]]) -> None:
    async with stdio_server() as (read_stream, write_stream):
        # fd 1 no longer is the wire here; this also drops buffered `print` output.
        with Path(os.devnull).open("w", encoding="utf-8") as sink, redirect_stdout(sink):
            options = server.create_initialization_options()
            await server.run(read_stream, write_stream, options, raise_exceptions=False)


def serve(profile: Profile) -> int:
    """Serve one profile over stdio until the client closes. Return the exit code."""
    report = _silence()
    guarded = "SUBLEDGER_AGENT" in os.environ  # read before this process sets it for itself
    os.environ["SUBLEDGER_AGENT"] = "1"  # the data layer refuses a real carve
    try:
        try:
            root = open_project(None).root
        except SubledgerError:
            root = None  # only the report resource needs the project of the start
        asyncio.run(_run(build_server(profile, report, root, guarded=guarded)))
    except KeyboardInterrupt:
        return 0
    except Exception as error:  # noqa: BLE001 - a traceback could hold row text
        report(type(error).__name__)
        return 1
    return 0
