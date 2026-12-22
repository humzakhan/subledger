"""Operations about Subledger itself."""

from pydantic import BaseModel

from subledger.api.catalog import COMMANDS
from subledger.api.models import CommandCatalog, CommandsRequest, DoctorRequest, SchemaRequest
from subledger.core.operation import OpResult

__all__ = ["list_commands", "run_doctor", "show_schema"]


def list_commands(request: CommandsRequest) -> OpResult[BaseModel]:
    """`meta.commands`: returns `CommandCatalog`."""
    return OpResult[BaseModel](data=CommandCatalog(catalog_version=1, commands=list(COMMANDS)))


def show_schema(request: SchemaRequest) -> OpResult[BaseModel]:
    """`meta.schema`: returns a JSON Schema object."""
    raise NotImplementedError


def run_doctor(request: DoctorRequest) -> OpResult[BaseModel]:
    """`meta.doctor`: returns `DoctorReport` (SPEC-013 section 1.8)."""
    raise NotImplementedError
