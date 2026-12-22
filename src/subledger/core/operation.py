"""Run one operation and wrap its result in an envelope (SPEC-002 section 1.4).

M0 scope: validate the request, call the handler, wrap the outcome. Dry run and idempotency
(REQ-002-11 to REQ-002-13) are M1. `run_operation` takes handlers as arguments and imports no
service module.
"""

import re
from collections.abc import Callable, Mapping
from typing import Generic, Protocol, Self, TypeVar

from pydantic import BaseModel, ConfigDict, ValidationError, model_validator

from subledger.core.envelope import Envelope
from subledger.core.errors import (
    DEFAULT_HINTS,
    ErrorCode,
    ErrorItem,
    OpFailure,
    SubledgerError,
    WarningItem,
)
from subledger.core.money import format_usd_micro
from subledger.core.types import JsonValue

__all__ = ["IdempotencyStore", "OpResult", "OperationSpec", "run_operation"]

R = TypeVar("R", bound=BaseModel)

_NAME_RE = re.compile(r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_-]*")
INTERNAL_MESSAGE = "An unexpected internal error occurred."


class OperationSpec(BaseModel):
    """What an operation is and which models it uses."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str  # "<noun>.<verb>", for example "data.import"
    mutating: bool
    costly: bool
    supports_dry_run: bool  # required True if mutating or costly
    supports_idempotency: bool  # required True if mutating
    request_model: type[BaseModel]
    response_model: type[BaseModel]

    @model_validator(mode="after")
    def _check_flags(self) -> Self:
        if _NAME_RE.fullmatch(self.name) is None:
            msg = "name must be <noun>.<verb>"
            raise ValueError(msg)
        if (self.mutating or self.costly) and not self.supports_dry_run:
            msg = "a mutating or costly operation must support dry run"
            raise ValueError(msg)
        if self.mutating and not self.supports_idempotency:
            msg = "a mutating operation must support idempotency"
            raise ValueError(msg)
        return self


class OpResult(BaseModel, Generic[R]):  # noqa: UP046 - pydantic generics are written with Generic
    """What a handler returns on success."""

    data: R | None = None
    warnings: list[WarningItem] = []
    run_id: str | None = None
    job_id: str | None = None
    cost_micro_usd: int | None = None


class IdempotencyStore(Protocol):
    """Storage for replaying a call with the same key (used from M1)."""

    def get(self, key: str, command: str) -> tuple[str, str] | None:
        """Return `(request_hash, envelope_json)` or None."""
        ...

    def put(self, key: str, command: str, request_hash: str, envelope_json: str) -> None:
        """Store the envelope for the key."""
        ...


def _pointer(location: tuple[int | str, ...]) -> str:
    if not location:
        return "(request)"
    return "/" + "/".join(str(part).replace("~", "~0").replace("/", "~1") for part in location)


def _validation_message(err: ValidationError) -> str:
    pointers = list(dict.fromkeys(_pointer(item["loc"]) for item in err.errors()))
    return "Request failed validation at: " + ", ".join(pointers) + "."


def _failure(
    errors: list[ErrorItem],
    data: JsonValue | None = None,
    run_id: str | None = None,
    job_id: str | None = None,
) -> Envelope:
    return Envelope(
        ok=False,
        data=data,
        warnings=[],
        errors=errors,
        run_id=run_id,
        job_id=job_id,
        cost_usd=None,
    )


def _single(code: ErrorCode, message: str) -> Envelope:
    return _failure([ErrorItem(code=code, message=message, hint=DEFAULT_HINTS[code])])


def _parse_request(
    spec: OperationSpec, raw_request: Mapping[str, JsonValue] | BaseModel
) -> BaseModel:
    if isinstance(raw_request, spec.request_model):
        return raw_request
    return spec.request_model.model_validate(raw_request)


def _succeed(spec: OperationSpec, result: OpResult[BaseModel]) -> Envelope:
    if result.data is not None and not isinstance(result.data, spec.response_model):
        msg = "handler returned the wrong response model"
        raise TypeError(msg)
    cost = None if result.cost_micro_usd is None else format_usd_micro(result.cost_micro_usd)
    return Envelope(
        ok=True,
        data=None if result.data is None else result.data.model_dump(mode="json"),
        warnings=result.warnings,
        errors=[],
        run_id=result.run_id,
        job_id=result.job_id,
        cost_usd=cost,
    )


def run_operation(
    spec: OperationSpec,
    handler: Callable[[BaseModel, bool], OpResult[BaseModel]],
    raw_request: Mapping[str, JsonValue] | BaseModel,
) -> Envelope:
    """Validate the request, call `handler(request, dry_run)` and return an envelope.

    A `SubledgerError` becomes one error item. An `OpFailure` keeps its errors and data. Any other
    exception becomes `E_INTERNAL` with a fixed message: its text and traceback never reach the
    envelope.
    """
    try:
        request = _parse_request(spec, raw_request)
    except ValidationError as err:
        return _single(ErrorCode.E_VALIDATION, _validation_message(err))
    try:
        return _succeed(spec, handler(request, False))
    except SubledgerError as err:
        return _failure([err.to_item()])
    except OpFailure as failure:
        data = None if failure.data is None else failure.data.model_dump(mode="json")
        return _failure(failure.errors, data, failure.run_id, failure.job_id)
    except Exception:  # noqa: BLE001 - the one wide catch: any other error becomes E_INTERNAL
        return _single(ErrorCode.E_INTERNAL, INTERNAL_MESSAGE)
