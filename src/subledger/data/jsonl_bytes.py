"""Read JSON Lines: UTF-8 (BOM allowed), one JSON object per line (REQ-006-33)."""

import json
from typing import Final, NoReturn

from pydantic import ConfigDict, TypeAdapter

__all__ = ["JsonlError", "read_jsonl_bytes"]

_OBJECT: Final = TypeAdapter(dict[str, object], config=ConfigDict(strict=True))


class JsonlError(ValueError):
    """The content is not JSON Lines. The message names a line number, never a value."""


def _pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    found = dict(pairs)
    if len(found) != len(pairs):
        raise ValueError
    return found


def _constant(_name: str) -> NoReturn:
    """`NaN` and `Infinity` are not JSON."""
    raise ValueError


def read_jsonl_bytes(content: bytes) -> tuple[list[str], list[dict[str, object]]]:
    """Return the columns, in order of first use, and one row per object.

    Blank lines are skipped. A key that a line leaves out is `None` in its row.
    """
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        msg = "The JSON Lines file is not UTF-8 text."
        raise JsonlError(msg) from None
    objects: list[dict[str, object]] = []
    for number, line in enumerate(text.split("\n"), start=1):
        if not line.strip():
            continue
        try:
            value: object = json.loads(line, object_pairs_hook=_pairs, parse_constant=_constant)
            objects.append(_OBJECT.validate_python(value))
        except (ValueError, RecursionError):
            msg = f"Line {number} is not one JSON object with distinct keys."
            raise JsonlError(msg) from None
    if not objects:
        msg = "The JSON Lines file has no row."
        raise JsonlError(msg)
    columns = list(dict.fromkeys(key for item in objects for key in item))
    return columns, [{name: item.get(name) for name in columns} for item in objects]
