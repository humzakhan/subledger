"""Core vocabulary shared by every slice: envelope, error and exit codes, IDs, money, privacy.

Everything in SPEC-002 section 1.1 is re-exported here. Core imports no heavy package.
"""

from subledger.core.envelope import Envelope
from subledger.core.errors import (
    DEFAULT_HINTS,
    WARNING_CODES,
    ErrorCode,
    ErrorItem,
    OpFailure,
    SubledgerError,
    WarningItem,
)
from subledger.core.exitcodes import EXIT_FOR_ERROR, ExitCode, exit_code_for
from subledger.core.fsio import atomic_write_bytes, atomic_write_text
from subledger.core.ids import canonical_json, content_id, random_id, sha256_bytes, sha256_file
from subledger.core.money import (
    CURRENCY_EXPONENTS,
    Money,
    format_amount,
    format_usd_micro,
    parse_amount,
    parse_usd_micro,
)
from subledger.core.operation import IdempotencyStore, OperationSpec, OpResult, run_operation
from subledger.core.privacy import (
    CORE_NETWORK_ALLOWLIST,
    Destination,
    DestinationKind,
    PrivacyClass,
    PrivacyPolicy,
    enforce_privacy,
)
from subledger.core.types import JsonValue, UtcTimestamp, utc_now_iso

__all__ = [
    "CORE_NETWORK_ALLOWLIST",
    "CURRENCY_EXPONENTS",
    "DEFAULT_HINTS",
    "EXIT_FOR_ERROR",
    "WARNING_CODES",
    "Destination",
    "DestinationKind",
    "Envelope",
    "ErrorCode",
    "ErrorItem",
    "ExitCode",
    "IdempotencyStore",
    "JsonValue",
    "Money",
    "OpFailure",
    "OpResult",
    "OperationSpec",
    "PrivacyClass",
    "PrivacyPolicy",
    "SubledgerError",
    "UtcTimestamp",
    "WarningItem",
    "atomic_write_bytes",
    "atomic_write_text",
    "canonical_json",
    "content_id",
    "enforce_privacy",
    "exit_code_for",
    "format_amount",
    "format_usd_micro",
    "parse_amount",
    "parse_usd_micro",
    "random_id",
    "run_operation",
    "sha256_bytes",
    "sha256_file",
    "utc_now_iso",
]
