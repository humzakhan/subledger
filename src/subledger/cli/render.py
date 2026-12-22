"""Human output for an envelope (SPEC-013 section 1.2). It shows only what the envelope holds."""

from pydantic import JsonValue

from subledger.core.envelope import Envelope

__all__ = ["human_errors", "human_summary"]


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


def human_summary(envelope: Envelope) -> str:
    """Return the text for stdout."""
    lines = _lines(envelope.data)
    lines += [f"warning[{item.code}]: {item.message}" for item in envelope.warnings]
    if envelope.ok and not lines:
        lines = ["ok"]
    return "".join(line + "\n" for line in lines)


def human_errors(envelope: Envelope) -> str:
    """Return the text for stderr."""
    return "".join(
        f"error[{item.code.value}]: {item.message}\nhint: {item.hint}\n" for item in envelope.errors
    )
