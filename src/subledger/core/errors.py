"""Error codes, warning codes, the error models and the exception types (SPEC-002 section 1.3).

`ErrorItem` and `WarningItem` live here, and `core.envelope` re-exports them, so that
`OpFailure` can hold `ErrorItem` without an import cycle between this module and the envelope.
"""

from collections.abc import Sequence
from enum import StrEnum
from typing import Final, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator

__all__ = [
    "DEFAULT_HINTS",
    "RETRYABLE_CODES",
    "WARNING_CODES",
    "ErrorCode",
    "ErrorItem",
    "OpFailure",
    "SubledgerError",
    "WarningItem",
]


class ErrorCode(StrEnum):
    """Every error code. A code is never renumbered, reused or removed."""

    E_INTERNAL = "E_INTERNAL"
    E_USAGE = "E_USAGE"
    E_VALIDATION = "E_VALIDATION"
    E_TASK_SPEC_INVALID = "E_TASK_SPEC_INVALID"
    E_TASK_NOT_FOUND = "E_TASK_NOT_FOUND"
    E_PROJECT_NOT_FOUND = "E_PROJECT_NOT_FOUND"
    E_PROJECT_EXISTS = "E_PROJECT_EXISTS"
    E_PROJECT_VERSION_UNSUPPORTED = "E_PROJECT_VERSION_UNSUPPORTED"
    E_HOLDOUT_LOCKED = "E_HOLDOUT_LOCKED"
    E_HOLDOUT_NOT_LOCKED = "E_HOLDOUT_NOT_LOCKED"
    E_HOLDOUT_TOO_SMALL = "E_HOLDOUT_TOO_SMALL"
    E_CHECK_UNKNOWN = "E_CHECK_UNKNOWN"
    E_MONEY_FLOAT = "E_MONEY_FLOAT"
    E_IDEMPOTENCY_CONFLICT = "E_IDEMPOTENCY_CONFLICT"
    E_SCHEMA_UNKNOWN = "E_SCHEMA_UNKNOWN"
    E_DATASET_NOT_FOUND = "E_DATASET_NOT_FOUND"
    E_RUN_NOT_FOUND = "E_RUN_NOT_FOUND"
    E_JOB_NOT_FOUND = "E_JOB_NOT_FOUND"
    E_CHAMPION_NOT_FOUND = "E_CHAMPION_NOT_FOUND"
    E_MODEL_UNKNOWN = "E_MODEL_UNKNOWN"
    E_MODEL_UNVERIFIED = "E_MODEL_UNVERIFIED"
    E_MODEL_TOO_LARGE = "E_MODEL_TOO_LARGE"
    E_SHAPE_NOT_IMPLEMENTED = "E_SHAPE_NOT_IMPLEMENTED"
    E_JOB_NOT_FINISHED = "E_JOB_NOT_FINISHED"
    E_CHECK_FAILED = "E_CHECK_FAILED"
    E_GATE_FAILED = "E_GATE_FAILED"
    E_GATE_EVIDENCE_NOT_REAL = "E_GATE_EVIDENCE_NOT_REAL"
    E_HOLDOUT_QUOTA = "E_HOLDOUT_QUOTA"
    E_BUDGET_EXCEEDED = "E_BUDGET_EXCEEDED"
    E_BUDGET_WOULD_EXCEED = "E_BUDGET_WOULD_EXCEED"
    E_NEEDS_REVIEW = "E_NEEDS_REVIEW"
    E_APPROVAL_REQUIRED = "E_APPROVAL_REQUIRED"
    E_BACKEND_UNAVAILABLE = "E_BACKEND_UNAVAILABLE"
    E_BACKEND_TRANSIENT = "E_BACKEND_TRANSIENT"
    E_JOB_FAILED = "E_JOB_FAILED"
    E_JOB_CANCELLED = "E_JOB_CANCELLED"
    E_JOB_TIMEOUT = "E_JOB_TIMEOUT"
    E_PROJECT_LOCKED = "E_PROJECT_LOCKED"
    E_PRIVACY_REFUSED = "E_PRIVACY_REFUSED"
    E_PIPELINE_INVALID = "E_PIPELINE_INVALID"
    E_BLOCK_UNKNOWN = "E_BLOCK_UNKNOWN"
    E_PLAN_STALE = "E_PLAN_STALE"


RETRYABLE_CODES: Final[frozenset[ErrorCode]] = frozenset(
    {
        ErrorCode.E_BACKEND_UNAVAILABLE,
        ErrorCode.E_BACKEND_TRANSIENT,
        ErrorCode.E_JOB_TIMEOUT,
        ErrorCode.E_PROJECT_LOCKED,
    }
)

WARNING_CODES: Final[frozenset[str]] = frozenset(
    {
        "idempotent_replay",
        "already_imported",
        "unmapped_columns",
        "quarantined_rows",
        "holdout_locked_overflow",
        "excluded_rows",
        "holdout_class_missing",
        "unchecked_field",
        "unreconciled_cost",
        "already_terminal",
        "suppressed_classes",
        "dry_run",
        "smoke_evidence",
        "tier_convention",
        "random_split",
        "upstream_not_champion",
        "budget_overrun",
        "rule_is_candidate",
        "improve_check_failed",
        "plugin_blocks",
        "plugin_skipped",
        "head_not_kept",
    }
)

DEFAULT_HINTS: Final[dict[ErrorCode, str]] = {
    ErrorCode.E_INTERNAL: "Report this as a bug and include the command you ran.",
    ErrorCode.E_USAGE: "Run the command with --help and fix the flags or arguments.",
    ErrorCode.E_VALIDATION: "Fix the fields named in the message and run the command again.",
    ErrorCode.E_TASK_SPEC_INVALID: "Fix task.yaml at the fields named in the message.",
    ErrorCode.E_TASK_NOT_FOUND: "List the tasks in the project and use one of those names.",
    ErrorCode.E_PROJECT_NOT_FOUND: "Run inside a project, or create one with project init.",
    ErrorCode.E_PROJECT_EXISTS: "Choose a new path, or open the existing project.",
    ErrorCode.E_PROJECT_VERSION_UNSUPPORTED: "Use a Subledger version that supports this project.",
    ErrorCode.E_HOLDOUT_LOCKED: "The holdout is locked. Work on the dev split only.",
    ErrorCode.E_HOLDOUT_NOT_LOCKED: "Carve and lock the holdout before you evaluate on it.",
    ErrorCode.E_HOLDOUT_TOO_SMALL: "Add more labelled rows, or lower the holdout size in the task.",
    ErrorCode.E_CHECK_UNKNOWN: "Use a check name that exists in the checks library.",
    ErrorCode.E_MONEY_FLOAT: "Pass money as integer minor units or as a decimal string.",
    ErrorCode.E_IDEMPOTENCY_CONFLICT: "Use a new idempotency key, or repeat the original request.",
    ErrorCode.E_SCHEMA_UNKNOWN: "Use one of the schema types that the schema command lists.",
    ErrorCode.E_DATASET_NOT_FOUND: "List the datasets of the task and use one of those ids.",
    ErrorCode.E_RUN_NOT_FOUND: "List the runs of the project and use one of those ids.",
    ErrorCode.E_JOB_NOT_FOUND: "List the jobs of the project and use one of those ids.",
    ErrorCode.E_CHAMPION_NOT_FOUND: "Promote a run of this task first, or name one with --run.",
    ErrorCode.E_MODEL_UNKNOWN: "Use a model id that the registry lists.",
    ErrorCode.E_MODEL_UNVERIFIED: "Verify the model at its source, then set verified to true.",
    ErrorCode.E_MODEL_TOO_LARGE: "Choose a model with at most 9,000,000,000 total parameters.",
    ErrorCode.E_SHAPE_NOT_IMPLEMENTED: "Use a shape that has an M0 recipe.",
    ErrorCode.E_JOB_NOT_FINISHED: "Wait for the job to succeed, then ask for its artifacts.",
    ErrorCode.E_CHECK_FAILED: "Read the failing check in the report and fix its cause.",
    ErrorCode.E_GATE_FAILED: "Read the gate report. Improve the model or change the task.",
    ErrorCode.E_GATE_EVIDENCE_NOT_REAL: "Run the gate on real evidence. Smoke cannot promote.",
    ErrorCode.E_HOLDOUT_QUOTA: "The holdout evaluation quota is used up. Ask the owner.",
    ErrorCode.E_BUDGET_EXCEEDED: "Spend reached the cap. Ask a person to review the budget.",
    ErrorCode.E_BUDGET_WOULD_EXCEED: "Lower the job cost, or ask a person to raise the cap.",
    ErrorCode.E_NEEDS_REVIEW: "A person must look at the output that failed a check.",
    ErrorCode.E_APPROVAL_REQUIRED: "A human must run this step at a terminal and confirm it.",
    ErrorCode.E_BACKEND_UNAVAILABLE: "Install the backend extra, or check that it is reachable.",
    ErrorCode.E_BACKEND_TRANSIENT: "Wait a moment and run the command again.",
    ErrorCode.E_JOB_FAILED: "Read the job log, fix the cause and submit a new job.",
    ErrorCode.E_JOB_CANCELLED: "Submit a new job if the work is still needed.",
    ErrorCode.E_JOB_TIMEOUT: "The job is still running. Wait again with a longer timeout.",
    ErrorCode.E_PROJECT_LOCKED: "Another process holds the project lock. Wait and run again.",
    ErrorCode.E_PRIVACY_REFUSED: "Change the privacy class, or choose a local destination.",
    ErrorCode.E_PIPELINE_INVALID: "Fix the pipeline file at each pointer, then run pipeline check.",
    ErrorCode.E_BLOCK_UNKNOWN: "List the blocks with block list and use one name@version.",
    ErrorCode.E_PLAN_STALE: "Run pipeline check again and pass the plan_hash it returns.",
}


def _unset(value: object) -> bool:
    return value is None


class ErrorItem(BaseModel):
    """One error in an envelope.

    The last five fields say how to repair a refused pipeline file (SPEC-015 section 1.6). They
    hold pointers, type and rule names and names of blocks, ports and steps: never a value of the
    file or of a row. A field that is not set is left out of the output.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    code: ErrorCode
    message: str  # one sentence, no stack trace, no row content
    hint: str  # what the caller can do next; never empty
    path: str | None = Field(default=None, exclude_if=_unset)  # a JSON pointer
    expected: str | None = Field(default=None, exclude_if=_unset)
    actual: str | None = Field(default=None, exclude_if=_unset)
    choices: list[str] | None = Field(default=None, exclude_if=_unset)
    next_tool: str | None = Field(default=None, exclude_if=_unset)

    @field_validator("hint")
    @classmethod
    def _hint_not_empty(cls, value: str) -> str:
        if not value.strip():
            msg = "hint must not be empty"
            raise ValueError(msg)
        return value


class WarningItem(BaseModel):
    """One warning in an envelope."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    code: str  # member of WARNING_CODES
    message: str

    @field_validator("code")
    @classmethod
    def _code_is_known(cls, value: str) -> str:
        if value not in WARNING_CODES:
            msg = "unknown warning code"
            raise ValueError(msg)
        return value


class SubledgerError(Exception):
    """One error. The hint defaults from `DEFAULT_HINTS`."""

    def __init__(  # noqa: PLR0913 - the fields of one ErrorItem
        self,
        code: ErrorCode,
        message: str,
        hint: str | None = None,
        *,
        path: str | None = None,
        expected: str | None = None,
        actual: str | None = None,
        choices: Sequence[str] | None = None,
        next_tool: str | None = None,
    ) -> None:
        super().__init__(message)
        self.path = path
        self.expected = expected
        self.actual = actual
        self.choices = None if choices is None else list(choices)
        self.next_tool = next_tool
        self.code = code
        self.message = message
        self.hint = DEFAULT_HINTS[code] if hint is None else hint

    def to_item(self) -> ErrorItem:
        """Return this error as an envelope item."""
        return ErrorItem(
            code=self.code,
            message=self.message,
            hint=self.hint,
            path=self.path,
            expected=self.expected,
            actual=self.actual,
            choices=self.choices,
            next_tool=self.next_tool,
        )


class OpFailure(Exception):  # noqa: N818 - the name is fixed by SPEC-002 section 1.4
    """Raised by a handler to return errors and data together."""

    def __init__(
        self,
        errors: Sequence[ErrorItem],
        data: BaseModel | None = None,
        run_id: str | None = None,
        job_id: str | None = None,
        warnings: Sequence[WarningItem] = (),
    ) -> None:
        if not errors:
            msg = "OpFailure needs at least one error"
            raise ValueError(msg)
        super().__init__(errors[0].message)
        self.errors: list[ErrorItem] = list(errors)
        self.data = data
        self.run_id = run_id
        self.job_id = job_id
        self.warnings: list[WarningItem] = list(warnings)

    @classmethod
    def from_error(cls, error: SubledgerError, data: BaseModel | None = None) -> Self:
        """Build a failure from one `SubledgerError` and optional data."""
        return cls([error.to_item()], data)
