"""Pure identity helpers and bounded streaming; no import-time side effects."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel


def canonical_json(value: Any) -> bytes:
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json")
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def identity(value: Any) -> str:
    return hashlib.sha256(canonical_json(value)).hexdigest()


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def hash_file(path: Path, *, max_bytes: int | None = None) -> tuple[str, int]:
    """Caller owns symlink and mount guards; byte hashing is always streamed."""
    from finlab.errors import FinlabError

    digest = hashlib.sha256()
    total = 0
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            total += len(chunk)
            if max_bytes is not None and total > max_bytes:
                raise FinlabError("size_limit", "Input exceeds byte limit.", exit_code=5)
            digest.update(chunk)
    return digest.hexdigest(), total
