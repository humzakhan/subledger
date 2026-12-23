"""What a feature module registers, the builders for it and the composition rules (REQ-001-44).

`compose_operations`, `compose_commands` and `compose_tools` join the features in order and raise
`ValueError` on a duplicate operation name, command path or tool name.
"""

from collections.abc import Callable, Iterable, Sequence
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Final, Literal, NamedTuple

from pydantic import BaseModel, ConfigDict

from subledger.api.models import ArgSpec, CommandSpec
from subledger.core.errors import OpFailure, SubledgerError
from subledger.core.operation import OperationSpec, OpResult

__all__ = [
    "RUN_OPTION",
    "TASK_OPTION",
    "UNEXPECTED",
    "Feature",
    "McpTool",
    "Operation",
    "argument",
    "command",
    "compose_commands",
    "compose_operations",
    "compose_tools",
    "flag",
    "operation",
    "option",
    "tool",
]

# The exception behind an `E_INTERNAL`. `registry.invoke` hands it to the surface.
UNEXPECTED: ContextVar[Exception | None] = ContextVar("unexpected", default=None)


class Operation(NamedTuple):
    spec: OperationSpec
    handler: Callable[[BaseModel, bool], OpResult[BaseModel]]


class McpTool(BaseModel):
    """One MCP tool (SPEC-013 section 1.9)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    profile: Literal["use", "research"]
    operation: str  # key in OPERATIONS
    cli_path: list[str]
    input_type: str  # the input fields, `?` marks an optional one
    output_type: str
    milestone: str
    description: str  # static: never document or project data


def _no_operations(_commands: Sequence[CommandSpec]) -> tuple[tuple[str, Operation], ...]:
    return ()


@dataclass(frozen=True, slots=True)
class Feature:
    """What one feature module registers.

    `operations` receives the composed command list, which only `meta.commands` returns.
    """

    operations: Callable[[Sequence[CommandSpec]], tuple[tuple[str, Operation], ...]] = (
        _no_operations
    )
    commands: tuple[CommandSpec, ...] = ()
    tools: tuple[McpTool, ...] = ()


def operation[Q: BaseModel](
    name: str,
    request_model: type[Q],
    response_model: type[BaseModel],
    handler: Callable[[Q], OpResult[BaseModel]],
    *,
    mutating: bool = False,
) -> tuple[str, Operation]:
    """Build one `OPERATIONS` entry.

    `OperationSpec` requires dry-run and idempotency support for a mutating operation (SPEC-002).
    No surface offers either yet: `CommandSpec.supports_*` are false (SPEC-013 REQ-013-02).
    """

    def call(request: BaseModel, _dry_run: bool) -> OpResult[BaseModel]:
        try:
            result = handler(request_model.model_validate(request))
            data = result.data
            if data is not None and not isinstance(data, response_model):
                # A union response: wrap the value in its root model.
                result = result.model_copy(update={"data": response_model.model_validate(data)})
            return result
        except (SubledgerError, OpFailure):
            raise
        except Exception as err:
            UNEXPECTED.set(err)  # the envelope never holds it
            raise

    spec = OperationSpec(
        name=name,
        mutating=mutating,
        costly=False,
        supports_dry_run=False,
        supports_idempotency=False,
        request_model=request_model,
        response_model=response_model,
    )
    return name, Operation(spec, call)


type _ArgType = Literal["str", "int", "path", "bool", "choice"]


def argument(name: str, type_: _ArgType, help_: str, *, required: bool = True) -> ArgSpec:
    """A positional argument."""
    return ArgSpec(
        name=name,
        kind="argument",
        type=type_,
        required=required,
        choices=None,
        repeatable=False,
        help=help_,
    )


def option(  # noqa: PLR0913 - one parameter per ArgSpec field, so the table stays data
    name: str,
    type_: _ArgType,
    help_: str,
    *,
    required: bool = False,
    choices: list[str] | None = None,
    repeatable: bool = False,
) -> ArgSpec:
    """A `--name value` option."""
    return ArgSpec(
        name=name,
        kind="option",
        type=type_,
        required=required,
        choices=choices,
        repeatable=repeatable,
        help=help_,
    )


def flag(name: str, help_: str) -> ArgSpec:
    """A `--name` switch."""
    return ArgSpec(
        name=name,
        kind="flag",
        type="bool",
        required=False,
        choices=None,
        repeatable=False,
        help=help_,
    )


TASK_OPTION: Final = option(
    "--task", "str", "Task name: the directory under tasks/ that holds task.yaml.", required=True
)
RUN_OPTION: Final = option(
    "--run", "str", "Run id (run_...) that `run start` returned.", required=True
)


def command(  # noqa: PLR0913 - one parameter per CommandSpec column of SPEC-013 1.3
    path: str,
    operation_name: str,
    summary: str,
    output_type: str,
    *,
    args: tuple[ArgSpec, ...] = (),
    mutating: bool = False,
    interactive_only: bool = False,
    errors: tuple[int, ...] = (),
) -> CommandSpec:
    """Build one `COMMANDS` entry. `compose_commands` fills `mcp_tool` from the tools."""
    return CommandSpec(
        path=path.split(),
        summary=summary,
        operation=operation_name,
        args=list(args),
        mutating=mutating,
        costly=False,
        supports_dry_run=False,
        supports_idempotency=False,
        interactive_only=interactive_only,
        output_type=output_type,
        exit_codes=sorted({0, 1, 2, *errors}),
        mcp_tool=None,
    )


def tool(  # noqa: PLR0913, PLR0917 - one parameter per column of the SPEC-013 1.9 table
    name: str,
    operation_name: str,
    cli_path: str,
    input_type: str,
    output_type: str,
    description: str,
    *,
    profile: Literal["use", "research"] = "research",
    milestone: str = "M0",
) -> McpTool:
    """Build one `TOOLS` entry."""
    return McpTool(
        name=name,
        profile=profile,
        operation=operation_name,
        cli_path=cli_path.split(),
        input_type=input_type,
        output_type=output_type,
        milestone=milestone,
        description=description,
    )


def _unique[T](items: Iterable[T], name_of: Callable[[T], str], kind: str) -> tuple[T, ...]:
    kept: dict[str, T] = {}
    for item in items:
        name = name_of(item)
        if name in kept:
            msg = f"duplicate {kind}: {name}"
            raise ValueError(msg)
        kept[name] = item
    return tuple(kept.values())


def compose_tools(features: Sequence[Feature]) -> tuple[McpTool, ...]:
    """Every tool: the `use` profile first, then in feature order."""
    every = (item for feature in features for item in feature.tools)
    tools = _unique(every, lambda item: item.name, "tool")
    return tuple(sorted(tools, key=lambda item: item.profile != "use"))


def compose_commands(features: Sequence[Feature]) -> tuple[CommandSpec, ...]:
    """Every command in feature order, with `mcp_tool` taken from the tool of its operation."""
    tool_of = {item.operation: item.name for item in compose_tools(features)}
    every = (
        item.model_copy(update={"mcp_tool": tool_of.get(item.operation)})
        for feature in features
        for item in feature.commands
    )
    return _unique(every, lambda item: " ".join(item.path), "command")


def compose_operations(
    features: Sequence[Feature], commands: Sequence[CommandSpec]
) -> dict[str, Operation]:
    """Every operation by name, in feature order."""
    every = (item for feature in features for item in feature.operations(commands))
    return dict(_unique(every, lambda item: item[0], "operation"))
