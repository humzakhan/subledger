"""Stable serialization, hash pins, and bounded artifact I/O."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[3]
LIMIT = 64 * 1024 * 1024


def _unique(pairs: list[tuple[str, Any]]) -> dict:
    result: dict = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _nonfinite(_: str) -> None:
    raise ValueError("non-finite JSON constant")


def loads(raw: str | bytes) -> Any:
    return json.loads(raw, object_pairs_hook=_unique, parse_constant=_nonfinite)


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path: Path, limit: int = LIMIT) -> Any:
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("artifact exceeds byte bound")
    return loads(raw)


def jsonl(path: Path) -> list[dict]:
    if path.stat().st_size > LIMIT:
        raise ValueError("JSONL exceeds byte bound")
    with path.open("rb") as stream:
        return [loads(line) for line in stream if line.strip()]


def write(path: Path, value: Any, *, pretty: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            encoded = ((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
                       .encode("utf-8") if pretty else canonical(value))
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def member(root: Path, relative: str) -> Path:
    base = root.resolve()
    path = (base / relative).resolve()
    if path == base or not path.is_relative_to(base):
        raise ValueError("artifact path escapes its manifest directory")
    return path


def read_pin(root: Path, pin: dict) -> Any:
    path = member(root, pin["path"])
    if path.stat().st_size != pin["bytes"] or sha(path) != pin["sha256"]:
        raise ValueError("artifact pin mismatch")
    return read(path)


def pin(root: Path, path: Path) -> dict:
    return {"path": path.relative_to(root).as_posix(), "sha256": sha(path),
            "bytes": path.stat().st_size}


def schema(name: str) -> dict:
    return read(REPO / "schemas" / "reader" / f"{name}-v1.json")
