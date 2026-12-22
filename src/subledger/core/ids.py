"""Canonical JSON, content IDs and hashing (SPEC-002 section 1.5)."""

import hashlib
import json
import math
import re
import secrets
from pathlib import Path

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.types import JsonValue

__all__ = ["canonical_json", "content_id", "random_id", "sha256_bytes", "sha256_file"]

_CHUNK_BYTES = 1024 * 1024
_ABSOLUTE_PATH_RE = re.compile(r"/|[A-Za-z]:\\")


def canonical_json(value: JsonValue) -> bytes:
    """Return the same bytes for equal values, whatever the key insertion order."""
    try:
        text = json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        )
    except ValueError as err:
        raise SubledgerError(
            ErrorCode.E_VALIDATION, "Value cannot be written as canonical JSON."
        ) from err
    return text.encode("utf-8")


def _is_path_key(key: str) -> bool:
    return key == "path" or key.endswith("_path")


def _reject_unstable(value: JsonValue, key: str | None) -> None:
    """Raise `E_VALIDATION` for a non-finite float or an absolute path under a path key."""
    if isinstance(value, float) and not math.isfinite(value):
        raise SubledgerError(ErrorCode.E_VALIDATION, "Value holds a NaN or infinite number.")
    if (
        isinstance(value, str)
        and key is not None
        and _is_path_key(key)
        and _ABSOLUTE_PATH_RE.match(value)
    ):
        raise SubledgerError(
            ErrorCode.E_VALIDATION,
            f"Field '{key}' holds an absolute path. Use a path relative to the project root.",
        )
    if isinstance(value, list):
        for item in value:
            _reject_unstable(item, None)
    elif isinstance(value, dict):
        for child_key, child in value.items():
            _reject_unstable(child, child_key)


def content_id(prefix: str, value: JsonValue) -> str:
    """Return `<prefix>_<first 16 hex of sha256 of the canonical JSON>`."""
    _reject_unstable(value, None)
    return f"{prefix}_{sha256_bytes(canonical_json(value))[:16]}"


def random_id(prefix: str) -> str:
    """Return `<prefix>_<16 random hex characters>`."""
    return f"{prefix}_{secrets.token_hex(8)}"


def sha256_bytes(data: bytes) -> str:
    """Return the full 64-character hex digest."""
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    """Return the hex digest of a file, read in 1 MiB chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(_CHUNK_BYTES):
            digest.update(chunk)
    return digest.hexdigest()
