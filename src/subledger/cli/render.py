"""Human output for an envelope (SPEC-013 section 1.2). It shows only what the envelope holds."""

import json
from typing import Final

from subledger.core.envelope import Envelope
from subledger.core.types import JsonValue

__all__ = ["human_errors", "human_summary"]

_SHORT: Final = 80  # characters of a nested value that still fits a summary line


def _lines(data: JsonValue) -> list[str]:
    if isinstance(data, dict):
        commands = data.get("commands")
        if isinstance(commands, list):
            return [
                f"subledger {' '.join(str(p) for p in item['path'])}: {item['summary']}"
                for item in commands
                if isinstance(item, dict) and isinstance(item["path"], list)
            ]
        checks = data.get("checks")
        if isinstance(checks, list):
            return [
                f"{item['status']:<4} {item['id']}: {item['message']}"
                for item in checks
                if isinstance(item, dict)
            ]
        return [f"{key}: {value}" for key, value in data.items()]
    return [] if data is None else [str(data)]


def _value(value: JsonValue) -> str:
    """One value on one line. A long list or object shows only its size."""
    if isinstance(value, str):
        return " ".join(value.split())
    text = json.dumps(value, separators=(",", ":"), ensure_ascii=False)
    if isinstance(value, dict | list) and len(text) > _SHORT:
        return f"[{len(value)} items]"
    return text


def _one_line(envelope: Envelope) -> str:
    data = envelope.data
    if not isinstance(data, dict):
        return "ok" if data is None else f"ok: {_value(data)}"
    parts = [f"{key}={_value(value)}" for key, value in data.items()]
    if envelope.job_id is not None and "job_id" not in data:
        parts.append(f"job_id={envelope.job_id}")
    return " ".join(["ok:", *parts])


def human_summary(envelope: Envelope) -> str:
    """Return the text for stdout: one line on success, the details of the data on a failure."""
    lines = [_one_line(envelope)] if envelope.ok else _lines(envelope.data)
    return "".join(line + "\n" for line in lines)


def human_errors(envelope: Envelope) -> str:
    """Return the text for stderr: the warnings, then each error with its hint."""
    warnings = "".join(f"warning[{item.code}]: {item.message}\n" for item in envelope.warnings)
    return warnings + "".join(
        f"error[{item.code.value}]: {item.message}\nhint: {item.hint}\n" for item in envelope.errors
    )
