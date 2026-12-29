"""Exit codes and the mapping from error codes to exit codes (SPEC-002 section 1.3)."""

from collections.abc import Sequence
from enum import IntEnum
from typing import Final

from subledger.core.errors import ErrorCode, ErrorItem

__all__ = ["EXIT_FOR_ERROR", "EXIT_PRECEDENCE", "ExitCode", "exit_code_for"]


class ExitCode(IntEnum):
    """Process exit codes. Code 1 is for uncaught exceptions only (decision D4)."""

    OK = 0
    INTERNAL = 1
    USAGE = 2
    CHECK_FAILED = 3
    GATE_FAILED = 4
    BUDGET = 5
    NEEDS_REVIEW = 6
    BACKEND = 7
    PRIVACY = 8


EXIT_FOR_ERROR: Final[dict[ErrorCode, ExitCode]] = {
    ErrorCode.E_INTERNAL: ExitCode.INTERNAL,
    ErrorCode.E_USAGE: ExitCode.USAGE,
    ErrorCode.E_VALIDATION: ExitCode.USAGE,
    ErrorCode.E_TASK_SPEC_INVALID: ExitCode.USAGE,
    ErrorCode.E_TASK_NOT_FOUND: ExitCode.USAGE,
    ErrorCode.E_PROJECT_NOT_FOUND: ExitCode.USAGE,
    ErrorCode.E_PROJECT_EXISTS: ExitCode.USAGE,
    ErrorCode.E_PROJECT_VERSION_UNSUPPORTED: ExitCode.USAGE,
    ErrorCode.E_HOLDOUT_LOCKED: ExitCode.USAGE,
    ErrorCode.E_HOLDOUT_NOT_LOCKED: ExitCode.USAGE,
    ErrorCode.E_HOLDOUT_TOO_SMALL: ExitCode.USAGE,
    ErrorCode.E_CHECK_UNKNOWN: ExitCode.USAGE,
    ErrorCode.E_MONEY_FLOAT: ExitCode.USAGE,
    ErrorCode.E_IDEMPOTENCY_CONFLICT: ExitCode.USAGE,
    ErrorCode.E_SCHEMA_UNKNOWN: ExitCode.USAGE,
    ErrorCode.E_DATASET_NOT_FOUND: ExitCode.USAGE,
    ErrorCode.E_RUN_NOT_FOUND: ExitCode.USAGE,
    ErrorCode.E_JOB_NOT_FOUND: ExitCode.USAGE,
    ErrorCode.E_CHAMPION_NOT_FOUND: ExitCode.USAGE,
    ErrorCode.E_MODEL_UNKNOWN: ExitCode.USAGE,
    ErrorCode.E_MODEL_UNVERIFIED: ExitCode.USAGE,
    ErrorCode.E_MODEL_TOO_LARGE: ExitCode.USAGE,
    ErrorCode.E_SHAPE_NOT_IMPLEMENTED: ExitCode.USAGE,
    ErrorCode.E_JOB_NOT_FINISHED: ExitCode.USAGE,
    ErrorCode.E_CHECK_FAILED: ExitCode.CHECK_FAILED,
    ErrorCode.E_GATE_FAILED: ExitCode.GATE_FAILED,
    ErrorCode.E_GATE_EVIDENCE_NOT_REAL: ExitCode.GATE_FAILED,
    ErrorCode.E_HOLDOUT_QUOTA: ExitCode.GATE_FAILED,
    ErrorCode.E_BUDGET_EXCEEDED: ExitCode.BUDGET,
    ErrorCode.E_BUDGET_WOULD_EXCEED: ExitCode.BUDGET,
    ErrorCode.E_NEEDS_REVIEW: ExitCode.NEEDS_REVIEW,
    ErrorCode.E_APPROVAL_REQUIRED: ExitCode.NEEDS_REVIEW,
    ErrorCode.E_BACKEND_UNAVAILABLE: ExitCode.BACKEND,
    ErrorCode.E_BACKEND_TRANSIENT: ExitCode.BACKEND,
    ErrorCode.E_JOB_FAILED: ExitCode.BACKEND,
    ErrorCode.E_JOB_CANCELLED: ExitCode.BACKEND,
    ErrorCode.E_JOB_TIMEOUT: ExitCode.BACKEND,
    ErrorCode.E_PROJECT_LOCKED: ExitCode.BACKEND,
    ErrorCode.E_PRIVACY_REFUSED: ExitCode.PRIVACY,
    ErrorCode.E_PIPELINE_INVALID: ExitCode.GATE_FAILED,  # exit 4 (SPEC-015 section 1.3)
    ErrorCode.E_BLOCK_UNKNOWN: ExitCode.USAGE,
    ErrorCode.E_PLAN_STALE: ExitCode.GATE_FAILED,
}

# Highest precedence first: 8 > 5 > 4 > 3 > 6 > 7 > 2 > 1.
EXIT_PRECEDENCE: Final[tuple[ExitCode, ...]] = (
    ExitCode.PRIVACY,
    ExitCode.BUDGET,
    ExitCode.GATE_FAILED,
    ExitCode.CHECK_FAILED,
    ExitCode.NEEDS_REVIEW,
    ExitCode.BACKEND,
    ExitCode.USAGE,
    ExitCode.INTERNAL,
)


def exit_code_for(errors: Sequence[ErrorItem]) -> ExitCode:
    """Return 0 for no errors, else the highest-precedence exit code among the errors."""
    codes = {EXIT_FOR_ERROR[error.code] for error in errors}
    for candidate in EXIT_PRECEDENCE:
        if candidate in codes:
            return candidate
    return ExitCode.OK
