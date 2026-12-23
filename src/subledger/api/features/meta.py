"""Subledger itself: `commands`, `schema`, `doctor`."""

from collections.abc import Sequence
from functools import partial

from subledger.api import meta
from subledger.api.features.common import (
    Feature,
    Operation,
    argument,
    command,
    operation,
    tool,
)
from subledger.api.models import (
    CommandCatalog,
    CommandSpec,
    CommandsRequest,
    DoctorReport,
    DoctorRequest,
    JsonSchemaDocument,
    SchemaRequest,
)
from subledger.api.schemas import SCHEMA_NAMES

__all__ = ["FEATURE"]


def _operations(commands: Sequence[CommandSpec]) -> tuple[tuple[str, Operation], ...]:
    return (
        operation(
            "meta.commands",
            CommandsRequest,
            CommandCatalog,
            partial(meta.list_commands, commands=commands),
        ),
        operation("meta.schema", SchemaRequest, JsonSchemaDocument, meta.show_schema),
        operation("meta.doctor", DoctorRequest, DoctorReport, meta.run_doctor),
    )


FEATURE = Feature(
    operations=_operations,
    commands=(
        command(
            "commands",
            "meta.commands",
            "List every command with its arguments, output type and exit codes. Start here.",
            "command-catalog",
        ),
        command(
            "schema",
            "meta.schema",
            "Print the JSON Schema of a named type.",
            "json-schema",
            args=(argument("TYPE", "str", f"One of: {', '.join(SCHEMA_NAMES)}."),),
        ),
        command(
            "doctor",
            "meta.doctor",
            "Check Python, packages, the project, the protected store and each task's isolation "
            "tier. Exit 3 means a check failed.",
            "doctor-report",
            errors=(3,),
        ),
    ),
    tools=(
        tool(
            "commands",
            "meta.commands",
            "commands",
            "{}",
            "CommandCatalog",
            "List every command line command with its arguments, output type and exit codes.",
        ),
        tool(
            "schema",
            "meta.schema",
            "schema",
            "{type}",
            "JSON Schema object",
            "Return the JSON Schema of a named type.",
        ),
        tool(
            "doctor",
            "meta.doctor",
            "doctor",
            "{project?}",
            "DoctorReport",
            "Check the installation and the project.",
        ),
    ),
)
