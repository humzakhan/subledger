"""Find planted sentinels in files and captured output (REQ-001-33)."""

import logging
import sqlite3
import warnings as warnings_module
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from subledger.storage.parquet import ParquetError, read_parquet

__all__ = ["LeakHit", "scan"]

_PARQUET_MAGIC: Final = b"PAR1"
_SQLITE_MAGIC: Final = b"SQLite format 3\x00"


@dataclass(frozen=True, slots=True)
class LeakHit:
    """A sentinel and where it was found. `where` is a path or a captured stream name."""

    sentinel: str
    where: str
    detail: str


def _values(value: object) -> Iterator[str]:
    """Yield every text inside a decoded value."""
    if isinstance(value, bytes):
        yield value.decode("utf-8", errors="replace")
    elif isinstance(value, dict):
        for key, item in value.items():  # pyright: ignore[reportUnknownVariableType] - decoded data
            yield from _values(key)  # pyright: ignore[reportUnknownArgumentType] - decoded data
            yield from _values(item)  # pyright: ignore[reportUnknownArgumentType] - decoded data
    elif isinstance(value, list | tuple):
        for item in value:  # pyright: ignore[reportUnknownVariableType] - decoded data
            yield from _values(item)  # pyright: ignore[reportUnknownArgumentType] - decoded data
    else:
        yield str(value)


def _parquet_texts(path: Path) -> Iterator[tuple[str, str]]:
    table = read_parquet(path)
    for key, item in table.metadata.items():
        yield "metadata", key.decode("utf-8", errors="replace")
        yield "metadata", item.decode("utf-8", errors="replace")
    for name in table.columns:
        yield "column name", name
    for row in table.rows:
        for name, value in row.items():
            for text in _values(value):
                yield f"column {name}", text


def _sqlite_texts(path: Path) -> Iterator[tuple[str, str]]:
    con = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    try:
        for line in con.iterdump():
            yield "dump", line
        # The dump escapes quotes and hex-encodes blobs, so read the values too.
        tables = con.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
        for (table,) in tables:
            quoted = str(table).replace('"', '""')
            for row in con.execute(f'SELECT * FROM "{quoted}"'):  # noqa: S608 - quoted name
                for text in _values(row):
                    yield f"table {table}", text
    finally:
        con.close()


def _file_texts(path: Path) -> Iterator[tuple[str, str]]:
    raw = path.read_bytes()
    if raw.startswith(_PARQUET_MAGIC):
        try:
            yield from list(_parquet_texts(path))
        except ParquetError:
            yield "raw bytes", raw.decode("utf-8", errors="replace")
    elif raw.startswith(_SQLITE_MAGIC):
        yield from _sqlite_texts(path)
    else:
        yield "raw bytes", raw.decode("utf-8", errors="replace")


def scan(  # noqa: PLR0913 - one argument per captured channel
    root: Path,
    sentinels: Sequence[str],
    *,
    stdout: str = "",
    stderr: str = "",
    log_records: Iterable[logging.LogRecord] = (),
    warnings: Iterable[object] = (),
) -> list[LeakHit]:
    """Scan every file under `root` and the captured output. Parquet and SQLite are decoded."""
    if not all(sentinels):
        msg = "a sentinel must not be empty"
        raise ValueError(msg)
    hits: dict[LeakHit, None] = {}

    def check(where: str, detail: str, text: str) -> None:
        for sentinel in sentinels:
            if sentinel in text:
                hits[LeakHit(sentinel, where, detail)] = None

    for path in sorted(root.rglob("*")):
        check(str(path), "file name", path.relative_to(root).as_posix())
        if path.is_file():
            for detail, text in _file_texts(path):
                check(str(path), detail, text)
    check("stdout", "captured", stdout)
    check("stderr", "captured", stderr)
    for record in log_records:
        check("log", record.name, record.getMessage())
        for text in _values(record.__dict__):
            check("log", record.name, text)
    for item in warnings:
        message = item.message if isinstance(item, warnings_module.WarningMessage) else item
        check("warnings", type(message).__name__, str(message))
    return list(hits)
