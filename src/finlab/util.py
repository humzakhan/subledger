"""Pure identity helpers and bounded streaming; no import-time side effects."""

from __future__ import annotations

import hashlib
import json
import re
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


def inline_value_spans(text: str, raw: str) -> list[tuple[int, int]]:
    """Exact visible substrings bounded by whitespace/colon inside one token.

    Whitespace equivalence permits PDF spacing variants; punctuation/digits are
    exact. Offsets address the original text. Callers require a unique span and
    cite the whole actual word box, never an invented character-level box.
    """
    parts = raw.split()
    if not parts:
        return []
    pattern = r"(?<![^\s:])" + r"\s+".join(re.escape(part) for part in parts) + r"(?=$|[\s:])"
    return [(match.start(), match.end()) for match in re.finditer(pattern, text)]


def load_json(path: Path, *, max_bytes: int = 1_048_576) -> dict[str, Any]:
    """Bounded operator/spec JSON; duplicate keys and nonfinite numbers fail."""
    from finlab.errors import FinlabError

    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate_key")
            result[key] = value
        return result

    def nonfinite(_: str) -> None:
        raise ValueError("nonfinite_number")

    try:
        with path.open("rb") as stream:
            payload = stream.read(max_bytes + 1)
        if len(payload) > max_bytes:
            raise ValueError("size_limit")
        result = json.loads(payload, object_pairs_hook=pairs, parse_constant=nonfinite)
        if not isinstance(result, dict):
            raise ValueError("object_required")
        return result
    except (OSError, UnicodeError, ValueError) as exc:
        raise FinlabError("invalid_json", "Cannot read a valid bounded JSON object.", exit_code=2) from exc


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
