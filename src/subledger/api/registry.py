"""`OPERATIONS`: every operation with its handler, built from the features. All surfaces call
`invoke`.
"""

import contextlib
import traceback
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Final, cast

from pydantic import BaseModel

from subledger.api.catalog import COMMANDS, FEATURES
from subledger.api.context import open_project
from subledger.api.features.common import UNEXPECTED, Operation, compose_operations
from subledger.core.envelope import Envelope
from subledger.core.operation import run_operation
from subledger.core.types import JsonValue

__all__ = ["COMMANDS", "OPERATIONS", "Operation", "invoke"]

OPERATIONS: Final[dict[str, Operation]] = compose_operations(FEATURES, COMMANDS)


def _log_traceback(request: Mapping[str, object] | BaseModel, error: Exception) -> None:
    """Keep the traceback of an `E_INTERNAL` in the protected store (SPEC-002 section 1.3).

    Best effort: with no project or no usable store there is no safe place for it, and the
    caller still gets the envelope.
    """
    flag = (
        request.get("project")
        if isinstance(request, Mapping)
        else getattr(request, "project", None)
    )
    with contextlib.suppress(Exception):  # logging must never replace the E_INTERNAL envelope
        store = open_project(Path(flag) if isinstance(flag, str | Path) else None).protected()
        store.write_traceback("".join(traceback.format_exception(error)))


def invoke(
    operation: str,
    request: Mapping[str, object] | BaseModel,
    *,
    on_unexpected: Callable[[Exception], None] | None = None,
) -> Envelope:
    """Run one operation by name and return its envelope.

    A surface may pass `on_unexpected` to learn the exception behind an `E_INTERNAL`. It must show
    the class name only: a message or a traceback may hold row content (REQ-013-35).
    """
    found = OPERATIONS[operation]
    UNEXPECTED.set(None)
    # `run_operation` validates a mapping itself and reports field pointers only.
    envelope = run_operation(found.spec, found.handler, cast("Mapping[str, JsonValue]", request))
    error = UNEXPECTED.get()
    if error is not None:
        _log_traceback(request, error)
        if on_unexpected is not None:
            on_unexpected(error)
    return envelope
