"""The Classify shape: `payee_key`, `shape_config` validation and the `classify/v1` recipe."""

from typing import Final

from pydantic import JsonValue

from subledger.shapes.descriptors import ConfigIssue

__all__ = ["ALLOWED_METRICS", "DEFAULT_PRIMARY", "payee_key", "validate_config"]

ALLOWED_METRICS: Final[tuple[str, ...]] = ("accuracy", "macro_f1", "accuracy_at_coverage")
DEFAULT_PRIMARY: Final = "macro_f1"


def payee_key(text: str) -> str:
    """Return the normalised payee of `text` (SPEC-004 section 1.4). "" never matches."""
    raise NotImplementedError


def validate_config(
    shape_config: dict[str, JsonValue],
    input_schema: dict[str, JsonValue],
    output_schema: dict[str, JsonValue],
) -> list[ConfigIssue]:
    """Return every problem in a Classify `shape_config`; [] means valid (REQ-004-05)."""
    raise NotImplementedError
