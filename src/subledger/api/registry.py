"""`OPERATIONS`: every M0 operation with its handler. All surfaces call `invoke`.

`OperationSpec` requires dry-run and idempotency support for a mutating operation (SPEC-002).
M0 surfaces offer neither: `CommandSpec.supports_*` are false (SPEC-013 REQ-013-02).
"""

import contextlib
import traceback
from collections.abc import Callable, Mapping
from contextvars import ContextVar
from pathlib import Path
from typing import Final, NamedTuple, cast

from pydantic import BaseModel

from subledger.api import data, evaluation, meta, model, predict, project, run
from subledger.api.catalog import COMMANDS
from subledger.api.context import open_project
from subledger.api.models import (
    CommandCatalog,
    CommandsRequest,
    DataCarveRequest,
    DoctorReport,
    DoctorRequest,
    EvalOutput,
    EvalRunRequest,
    JsonSchemaDocument,
    ModelPromoteRequest,
    PredictOutput,
    PredictRunRequest,
    ProjectInfo,
    ProjectInitRequest,
    RunStartRequest,
    RunStartResult,
    SchemaRequest,
)
from subledger.core.envelope import Envelope
from subledger.core.errors import OpFailure, SubledgerError
from subledger.core.operation import OperationSpec, OpResult, run_operation
from subledger.core.types import JsonValue
from subledger.data.models import ImportResult
from subledger.scoring.models import Champion

__all__ = ["COMMANDS", "OPERATIONS", "Operation", "invoke"]

_UNEXPECTED: ContextVar[Exception | None] = ContextVar("unexpected", default=None)


class Operation(NamedTuple):
    spec: OperationSpec
    handler: Callable[[BaseModel, bool], OpResult[BaseModel]]


def _operation[Q: BaseModel](
    name: str,
    request_model: type[Q],
    response_model: type[BaseModel],
    handler: Callable[[Q], OpResult[BaseModel]],
    *,
    mutating: bool = False,
) -> tuple[str, Operation]:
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
            _UNEXPECTED.set(err)  # `invoke` hands it to the surface; the envelope never holds it
            raise

    spec = OperationSpec(
        name=name,
        mutating=mutating,
        costly=False,
        supports_dry_run=False,  # M1 (SPEC-002 section 1.4)
        supports_idempotency=False,
        request_model=request_model,
        response_model=response_model,
    )
    return name, Operation(spec, call)


OPERATIONS: Final[dict[str, Operation]] = dict(
    (
        _operation(
            "project.init", ProjectInitRequest, ProjectInfo, project.init_project, mutating=True
        ),
        _operation("data.carve", DataCarveRequest, ImportResult, data.carve_data, mutating=True),
        _operation("run.start", RunStartRequest, RunStartResult, run.start_run, mutating=True),
        _operation("eval.run", EvalRunRequest, EvalOutput, evaluation.run_eval, mutating=True),
        _operation(
            "model.promote", ModelPromoteRequest, Champion, model.promote_model, mutating=True
        ),
        _operation(
            "predict.run", PredictRunRequest, PredictOutput, predict.run_predict, mutating=True
        ),
        _operation("meta.commands", CommandsRequest, CommandCatalog, meta.list_commands),
        _operation("meta.schema", SchemaRequest, JsonSchemaDocument, meta.show_schema),
        _operation("meta.doctor", DoctorRequest, DoctorReport, meta.run_doctor),
    )
)


def _log_traceback(request: Mapping[str, object] | BaseModel, error: Exception) -> None:
    """Keep the traceback of an `E_INTERNAL` in the protected store (SPEC-002 section 1.3).

    Best effort: with no project or no usable store there is no safe place for it, and the
    caller still gets the envelope.
    """
    flag = (
        request.get("project")
        if isinstance(request, Mapping)
        else getattr(request, "project", None)
    )
    with contextlib.suppress(Exception):  # logging must never replace the E_INTERNAL envelope
        store = open_project(Path(flag) if isinstance(flag, str | Path) else None).protected()
        store.write_traceback("".join(traceback.format_exception(error)))


def invoke(
    operation: str,
    request: Mapping[str, object] | BaseModel,
    *,
    on_unexpected: Callable[[Exception], None] | None = None,
) -> Envelope:
    """Run one operation by name and return its envelope.

    A surface may pass `on_unexpected` to learn the exception behind an `E_INTERNAL`. It must show
    the class name only: a message or a traceback may hold row content (REQ-013-35).
    """
    found = OPERATIONS[operation]
    _UNEXPECTED.set(None)
    # `run_operation` validates a mapping itself and reports field pointers only.
    envelope = run_operation(found.spec, found.handler, cast("Mapping[str, JsonValue]", request))
    error = _UNEXPECTED.get()
    if error is not None:
        _log_traceback(request, error)
        if on_unexpected is not None:
            on_unexpected(error)
    return envelope
