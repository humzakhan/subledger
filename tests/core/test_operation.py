"""REQ-002-08 and REQ-002-09: run_operation turns every outcome into an envelope."""

from pydantic import BaseModel, ConfigDict

from subledger.core import (
    Envelope,
    ErrorCode,
    ErrorItem,
    OperationSpec,
    OpFailure,
    OpResult,
    SubledgerError,
    WarningItem,
    run_operation,
)

ROW_TEXT = "ACME-INVOICE-4711 row text"


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    count: int


class _Response(BaseModel):
    echo: str


_SPEC = OperationSpec(
    name="check.run",
    mutating=False,
    costly=False,
    supports_dry_run=False,
    supports_idempotency=False,
    request_model=_Request,
    response_model=_Response,
)


def _run(handler: object, raw: dict[str, object] | None = None) -> Envelope:
    request = raw if raw is not None else {"name": "n", "count": 1}
    return run_operation(_SPEC, handler, request)  # type: ignore[arg-type]


def test_req_002_08_handler_errors_become_envelope() -> None:
    """REQ-002-08: SubledgerError, OpFailure and invalid requests become envelopes."""

    def raises_error(_request: BaseModel, _dry_run: bool) -> OpResult[BaseModel]:
        raise SubledgerError(ErrorCode.E_CHECK_FAILED, "A check failed.")

    envelope = _run(raises_error)
    assert envelope.ok is False
    assert envelope.data is None
    assert len(envelope.errors) == 1
    assert envelope.errors[0].code is ErrorCode.E_CHECK_FAILED
    assert envelope.errors[0].message == "A check failed."
    assert envelope.errors[0].hint

    def raises_failure(_request: BaseModel, _dry_run: bool) -> OpResult[BaseModel]:
        errors = [
            ErrorItem(code=ErrorCode.E_GATE_FAILED, message="Gate failed.", hint="Improve it."),
            ErrorItem(code=ErrorCode.E_CHECK_FAILED, message="Check failed.", hint="Fix it."),
        ]
        warnings = [WarningItem(code="smoke_evidence", message="Smoke only.")]
        raise OpFailure(
            errors, _Response(echo="summary"), run_id="run_1", job_id="job_1", warnings=warnings
        )

    envelope = _run(raises_failure)
    assert envelope.ok is False
    assert [e.code for e in envelope.errors] == [ErrorCode.E_GATE_FAILED, ErrorCode.E_CHECK_FAILED]
    assert envelope.data == {"echo": "summary"}
    assert [w.code for w in envelope.warnings] == ["smoke_evidence"]
    assert (envelope.run_id, envelope.job_id) == ("run_1", "job_1")

    calls: list[object] = []

    def handler(request: BaseModel, dry_run: bool) -> OpResult[BaseModel]:
        calls.append((request, dry_run))
        return OpResult(data=_Response(echo="done"))

    envelope = _run(handler)
    assert envelope.ok is True
    assert envelope.data == {"echo": "done"}
    assert len(calls) == 1

    calls.clear()
    envelope = _run(handler, {"name": ROW_TEXT, "count": ROW_TEXT, "bogus": ROW_TEXT})
    assert calls == []
    assert envelope.ok is False
    assert envelope.errors[0].code is ErrorCode.E_VALIDATION
    message = envelope.errors[0].message
    assert "/count" in message
    assert "/bogus" in message
    assert ROW_TEXT not in message
    assert "ACME" not in envelope.to_json_line()


def test_req_002_09_unexpected_exception_is_internal() -> None:
    """REQ-002-09: any other exception is E_INTERNAL with a fixed message and no text leak."""

    def explodes(_request: BaseModel, _dry_run: bool) -> OpResult[BaseModel]:
        msg = ROW_TEXT
        raise RuntimeError(msg)

    first = _run(explodes)
    assert first.ok is False
    assert [e.code for e in first.errors] == [ErrorCode.E_INTERNAL]
    assert ROW_TEXT not in first.to_json_line()
    assert "Traceback" not in first.to_json_line()
    assert "RuntimeError" not in first.to_json_line()

    def explodes_differently(_request: BaseModel, _dry_run: bool) -> OpResult[BaseModel]:
        msg = "another text"
        raise ValueError(msg)

    second = _run(explodes_differently)
    assert second.errors[0].message == first.errors[0].message
