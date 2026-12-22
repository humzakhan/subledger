"""`OPERATIONS`: every M0 operation with its handler. All surfaces call `invoke`.

`OperationSpec` requires dry-run and idempotency support for a mutating operation (SPEC-002).
M0 surfaces offer neither: `CommandSpec.supports_*` are false (SPEC-013 REQ-013-02).
"""

from collections.abc import Callable, Mapping
from contextvars import ContextVar
from typing import Final, NamedTuple

from pydantic import BaseModel, ValidationError

from subledger.api import data, evaluation, meta, model, predict, project, run
from subledger.api.catalog import COMMANDS
from subledger.api.models import (
    CommandCatalog,
    CommandsRequest,
    DataCarveRequest,
    DoctorReport,
    DoctorRequest,
    EvalRunRequest,
    JsonSchemaDocument,
    ModelPromoteRequest,
    PredictRunRequest,
    ProjectInfo,
    ProjectInitRequest,
    RunStartRequest,
    RunStartResult,
    SchemaRequest,
)
from subledger.core.envelope import Envelope
from subledger.core.errors import (
    DEFAULT_HINTS,
    ErrorCode,
    ErrorItem,
    OpFailure,
    SubledgerError,
)
from subledger.core.operation import OperationSpec, OpResult, run_operation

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
            return handler(request_model.model_validate(request))
        except (SubledgerError, OpFailure):
            raise
        except Exception as err:
            _UNEXPECTED.set(err)  # `invoke` hands it to the surface; the envelope never holds it
            raise

    spec = OperationSpec(
        name=name,
        mutating=mutating,
        costly=False,
        supports_dry_run=mutating,
        supports_idempotency=mutating,
        request_model=request_model,
        response_model=response_model,
    )
    return name, Operation(spec, call)


OPERATIONS: Final[dict[str, Operation]] = dict(
    (
        _operation(
            "project.init", ProjectInitRequest, ProjectInfo, project.init_project, mutating=True
        ),
        _operation("data.carve", DataCarveRequest, BaseModel, data.carve_data, mutating=True),
        _operation("run.start", RunStartRequest, RunStartResult, run.start_run, mutating=True),
        _operation("eval.run", EvalRunRequest, BaseModel, evaluation.run_eval, mutating=True),
        _operation(
            "model.promote", ModelPromoteRequest, BaseModel, model.promote_model, mutating=True
        ),
        _operation("predict.run", PredictRunRequest, BaseModel, predict.run_predict, mutating=True),
        _operation("meta.commands", CommandsRequest, CommandCatalog, meta.list_commands),
        _operation("meta.schema", SchemaRequest, JsonSchemaDocument, meta.show_schema),
        _operation("meta.doctor", DoctorRequest, DoctorReport, meta.run_doctor),
    )
)


def _invalid_request(err: ValidationError) -> Envelope:
    fields = ", ".join(sorted({"/" + str(item["loc"][0]) for item in err.errors() if item["loc"]}))
    item = ErrorItem(
        code=ErrorCode.E_VALIDATION,
        message=f"Request failed validation at: {fields or '(request)'}.",
        hint=DEFAULT_HINTS[ErrorCode.E_VALIDATION],
    )
    return Envelope(
        ok=False,
        data=None,
        warnings=[],
        errors=[item],
        run_id=None,
        job_id=None,
        cost_usd=None,
    )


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
    if not isinstance(request, BaseModel):
        try:
            request = found.spec.request_model.model_validate(request)
        except ValidationError as err:
            return _invalid_request(err)
    envelope = run_operation(found.spec, found.handler, request)
    error = _UNEXPECTED.get()
    if error is not None and on_unexpected is not None:
        on_unexpected(error)
    return envelope
