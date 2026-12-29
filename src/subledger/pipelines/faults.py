"""The faults of a pipeline file, each with what is needed to repair it (SPEC-015 section 1.6).

`expected` and `actual` are type names, rule names and fixed words, and `choices` holds names of
keys, blocks, ports and steps. No fault holds a config value or row text. A key or name of the
file that is not a plain identifier shows as `*`.
"""

import re
from collections.abc import Iterable
from typing import Final

from subledger.core.errors import DEFAULT_HINTS, ErrorCode, ErrorItem, OpFailure

__all__ = ["Faults", "kind_of", "pointer_of"]

_SEGMENT: Final = re.compile(r"[A-Za-z0-9_.@-]{1,64}")
_KINDS: Final = (
    (type(None), "null"),
    (bool, "boolean"),
    (int, "integer"),
    (float, "number"),
    (str, "string"),
    (dict, "mapping"),
    (list, "list"),
)


def kind_of(value: object) -> str:
    """The type name of a value of the file. Never the value."""
    return next((name for kind, name in _KINDS if isinstance(value, kind)), "other type")


def _shown(part: object) -> str:
    return str(part) if _SEGMENT.fullmatch(str(part)) else "*"


def pointer_of(*path: object) -> str:
    return "/" + "/".join(_shown(part) for part in path)


_MAX_FAULTS: Final = 50  # returned to the caller


class Faults:
    def __init__(self) -> None:
        self.items: list[ErrorItem] = []

    def add(  # noqa: PLR0913 - the parts of one repairable error
        self,
        rule: str,
        path: tuple[object, ...],
        text: str,
        *,
        expected: str,
        actual: str,
        choices: Iterable[str] | None = None,
        next_tool: str = "pipeline_check",
        hint: str | None = None,
        code: ErrorCode = ErrorCode.E_PIPELINE_INVALID,
    ) -> None:
        pointer = pointer_of(*path)
        self.items.append(
            ErrorItem(
                code=code,
                message=f"{rule} {pointer}: {text}",
                hint=DEFAULT_HINTS[code] if hint is None else hint,
                path=pointer,
                expected=expected,
                actual=actual,
                choices=None if choices is None else [_shown(item) for item in choices],
                next_tool=next_tool,
            )
        )

    def stop(self) -> None:
        """Refuse when there is any fault.

        A file whose only faults are V9 keeps the privacy code. With any other fault every item
        is `E_PIPELINE_INVALID` (SPEC-015 section 1.3).
        """
        if not self.items:
            return
        items = self.items[:_MAX_FAULTS]
        if any(item.code is not ErrorCode.E_PRIVACY_REFUSED for item in self.items):
            code = ErrorCode.E_PIPELINE_INVALID
            items = [item.model_copy(update={"code": code}) for item in items]
        raise OpFailure(items)
