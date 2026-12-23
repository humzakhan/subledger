"""Read CSV bytes in memory, every column as text (ADR-004, REQ-006-01).

A source holds rows that go to the holdout, so it is never written to a file to be parsed
(SPEC-006, RISK-02). pyarrow parses the bytes. DuckDB names duplicate columns.
"""

# pyarrow ships no stubs; these rules cannot pass for any call into it.
# pyright: reportMissingTypeStubs=false, reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false, reportUnknownArgumentType=false

import unicodedata
from typing import Protocol

import duckdb
import pyarrow as pa
import pyarrow.csv as pa_csv

__all__ = ["CsvError", "read_csv_bytes"]


class CsvError(ValueError):
    """The content is not a readable UTF-8 CSV with a header row."""


class _InvalidRow(Protocol):
    """What pyarrow tells of a row with a wrong field count. Its text is never used."""

    number: int  # the header is record 1; known because one thread reads
    expected_columns: int
    actual_columns: int


def _column_name(header: str, index: int, count: int) -> str:
    """Spaces around a name go (a tab stays); an unnamed column is `column<index>`."""
    start, end = 0, len(header)
    while start < end and unicodedata.category(header[start]) == "Zs":
        start += 1
    while end > start and unicodedata.category(header[end - 1]) == "Zs":
        end -= 1
    return header[start:end] or f"column{index:0{len(str(count - 1))}}"


def read_csv_bytes(content: bytes) -> tuple[list[str], list[tuple[object, ...]]]:
    """Return the column names and rows. An empty cell, quoted or not, is None."""
    data = content.removeprefix(b"\xef\xbb\xbf").lstrip(b"\r\n")  # blank lines before the header
    if not data.strip():
        raise CsvError("The CSV file has no header row.")
    if not data.endswith((b"\n", b"\r")):
        data += b"\n"  # pyarrow needs the line end of a header with no rows
    read = pa_csv.ReadOptions(use_threads=False, block_size=len(data) + 1)  # no row is split
    wrong: list[str] = []

    def refuse(row: _InvalidRow) -> str:
        wrong.append(
            "A row has a different number of fields than the header: "
            f"data row {row.number - 1} has {row.actual_columns}, "
            f"the header has {row.expected_columns}."
        )
        return "error"

    def skip(row: _InvalidRow) -> str:
        return "skip"

    try:
        data.decode()  # pyarrow prints a traceback when it cannot decode a row that it refuses
        # This pass reads the names only; the next one numbers the rows and refuses them.
        parse = pa_csv.ParseOptions(newlines_in_values=True, invalid_row_handler=skip)
        with pa_csv.open_csv(pa.BufferReader(data), read, parse) as reader:
            headers: list[str] = reader.schema.names
        # A blank line is a row only when there is one column: its empty cell.
        parse = pa_csv.ParseOptions(
            newlines_in_values=True,
            ignore_empty_lines=len(headers) > 1,
            invalid_row_handler=refuse,
        )
        convert = pa_csv.ConvertOptions(
            column_types=dict.fromkeys(headers, pa.string()),
            null_values=[""],
            strings_can_be_null=True,
        )
        table = pa_csv.read_csv(pa.BufferReader(data), read, parse, convert)
        names = [_column_name(name, i, len(headers)) for i, name in enumerate(headers)]
        con = duckdb.connect()
        try:
            relation = con.from_arrow(table.rename_columns(names))
            return [str(name) for name in relation.columns], relation.fetchall()
        finally:
            con.close()
    except (pa.ArrowException, duckdb.Error, UnicodeError):
        # A parser message quotes the offending line and a decode error holds the whole source.
        # The new error is raised after this block, so that neither stays as its context.
        unreadable = "The file is not a readable UTF-8 CSV with a header row."
        message = wrong[0] if wrong else unreadable
    raise CsvError(message) from None
