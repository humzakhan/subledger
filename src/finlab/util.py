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


def source_fingerprint() -> str:
    """Hash installed package sources/assets, including uncommitted code.

    This works from a wheel without Git and records observed content rather
    than claiming an installed version string identifies a dirty checkout.
    Dependencies/backend versions remain separate declared stage inputs.
    """
    package_root = Path(__file__).parent
    items: list[tuple[str, str]] = []
    for path in sorted(package_root.rglob("*")):
        if "__pycache__" in path.parts:
            continue
        if path.is_symlink():
            from finlab.errors import FinlabError
            raise FinlabError("unsafe_runtime", "Runtime package assets must not be symlinks.")
        if not path.is_file():
            continue
        digest, _ = hash_file(path, max_bytes=64 * 1024 * 1024)
        items.append((path.relative_to(package_root).as_posix(), digest))
    return identity(items)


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
