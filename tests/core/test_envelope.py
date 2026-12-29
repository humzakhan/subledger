"""REQ-002-01: the envelope has exactly the specified fields, and the code table is fixed."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from subledger.core import Envelope, ErrorCode, ErrorItem, WarningItem, exit_code_for
from subledger.core.errors import RETRYABLE_CODES
from subledger.core.exitcodes import EXIT_FOR_ERROR

SNAPSHOTS = Path(__file__).resolve().parent / "snapshots"

# Literal lists typed from SPEC-002 sections 1.2 and 1.3. The snapshot files are written from them.
ENVELOPE_FIELDS = ["ok", "data", "warnings", "errors", "run_id", "job_id", "cost_usd"]
ERROR_TABLE = {
    "E_INTERNAL": (1, False),
    "E_USAGE": (2, False),
    "E_VALIDATION": (2, False),
    "E_TASK_SPEC_INVALID": (2, False),
    "E_TASK_NOT_FOUND": (2, False),
    "E_PROJECT_NOT_FOUND": (2, False),
    "E_PROJECT_EXISTS": (2, False),
    "E_PROJECT_VERSION_UNSUPPORTED": (2, False),
    "E_HOLDOUT_LOCKED": (2, False),
    "E_HOLDOUT_NOT_LOCKED": (2, False),
    "E_HOLDOUT_TOO_SMALL": (2, False),
    "E_CHECK_UNKNOWN": (2, False),
    "E_MONEY_FLOAT": (2, False),
    "E_IDEMPOTENCY_CONFLICT": (2, False),
    "E_SCHEMA_UNKNOWN": (2, False),
    "E_DATASET_NOT_FOUND": (2, False),
    "E_RUN_NOT_FOUND": (2, False),
    "E_JOB_NOT_FOUND": (2, False),
    "E_CHAMPION_NOT_FOUND": (2, False),
    "E_MODEL_UNKNOWN": (2, False),
    "E_MODEL_UNVERIFIED": (2, False),
    "E_MODEL_TOO_LARGE": (2, False),
    "E_SHAPE_NOT_IMPLEMENTED": (2, False),
    "E_JOB_NOT_FINISHED": (2, False),
    "E_CHECK_FAILED": (3, False),
    "E_GATE_FAILED": (4, False),
    "E_GATE_EVIDENCE_NOT_REAL": (4, False),
    "E_HOLDOUT_QUOTA": (4, False),
    "E_BUDGET_EXCEEDED": (5, False),
    "E_BUDGET_WOULD_EXCEED": (5, False),
    "E_NEEDS_REVIEW": (6, False),
    "E_APPROVAL_REQUIRED": (6, False),
    "E_BACKEND_UNAVAILABLE": (7, True),
    "E_BACKEND_TRANSIENT": (7, True),
    "E_JOB_FAILED": (7, False),
    "E_JOB_CANCELLED": (7, False),
    "E_JOB_TIMEOUT": (7, True),
    "E_PROJECT_LOCKED": (7, True),
    "E_PRIVACY_REFUSED": (8, False),
    "E_PIPELINE_INVALID": (4, False),
    "E_BLOCK_UNKNOWN": (2, False),
    "E_PLAN_STALE": (4, False),
}


def _envelope(**changes: object) -> dict[str, object]:
    base: dict[str, object] = {
        "ok": True,
        "data": None,
        "warnings": [],
        "errors": [],
        "run_id": None,
        "job_id": None,
        "cost_usd": None,
    }
    return base | changes


def test_req_002_01_exact_fields_no_extras() -> None:
    """REQ-002-01: exact fields, no extras, ok matches errors, code table equals the literal."""
    assert list(Envelope.model_fields) == ENVELOPE_FIELDS
    Envelope.model_validate(_envelope())
    with pytest.raises(ValidationError):
        Envelope.model_validate(_envelope(extra_field=1))

    item = ErrorItem(code=ErrorCode.E_USAGE, message="Bad flag.", hint="Fix it.")
    with pytest.raises(ValidationError):
        Envelope.model_validate(_envelope(ok=True, errors=[item]))
    with pytest.raises(ValidationError):
        Envelope.model_validate(_envelope(ok=False, errors=[]))
    ok_with_warning = _envelope(warnings=[WarningItem(code="dry_run", message="Dry run.")])
    assert Envelope.model_validate(ok_with_warning).ok is True
    failed_with_warning = _envelope(
        ok=False, errors=[item], warnings=[WarningItem(code="dry_run", message="Dry run.")]
    )
    assert Envelope.model_validate(failed_with_warning).ok is False

    code_table = {
        code.value: (int(EXIT_FOR_ERROR[code]), code in RETRYABLE_CODES) for code in ErrorCode
    }
    assert code_table == ERROR_TABLE
    snapshot = json.loads((SNAPSHOTS / "error_codes.json").read_text(encoding="utf-8"))
    assert snapshot == {code: {"exit": e, "retryable": r} for code, (e, r) in ERROR_TABLE.items()}
    assert list(snapshot) == list(ERROR_TABLE)

    schema = json.loads((SNAPSHOTS / "envelope.schema.json").read_text(encoding="utf-8"))
    assert Envelope.model_json_schema() == schema
    assert list(schema["properties"]) == ENVELOPE_FIELDS
    assert exit_code_for([]) == 0
