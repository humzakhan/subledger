"""Read and write Parquet. Only this module and `data/csv_bytes.py` call pyarrow."""

# pyarrow ships no stubs; these four rules cannot pass for any call into it.
# pyright: reportMissingTypeStubs=false, reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false, reportUnknownArgumentType=false

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pyarrow as pa
import pyarrow.parquet as pq

__all__ = ["ColumnKind", "ParquetData", "ParquetError", "parquet_bytes", "read_parquet"]

ColumnKind = Literal["string", "int64"]


class ParquetError(ValueError):
    """The content is not a readable Parquet file."""


@dataclass(frozen=True, slots=True)
class ParquetData:
    """A decoded file. `metadata` is the key-value metadata of the schema."""

    columns: list[str]
    float_columns: frozenset[str]
    rows: list[dict[str, object]]
    metadata: dict[bytes, bytes]


def parquet_bytes(
    columns: Mapping[str, ColumnKind],
    rows: Sequence[Mapping[str, object]],
    *,
    required: bool = False,
) -> bytes:
    """Return a Parquet file with exactly these columns, in this order.

    With `required`, the columns are declared not null.
    """
    kinds = {"string": pa.string(), "int64": pa.int64()}
    schema = pa.schema(
        [pa.field(name, kinds[kind], not required) for name, kind in columns.items()]
    )
    table = pa.Table.from_pylist(list(rows), schema=schema)
    sink = pa.BufferOutputStream()
    pq.write_table(table, sink)
    return sink.getvalue().to_pybytes()


def read_parquet(source: Path | bytes, columns: Sequence[str] | None = None) -> ParquetData:
    """Decode a file or its bytes. `ParquetError` when it is not readable."""
    wanted = None if columns is None else list(columns)
    try:
        opened = pa.BufferReader(source) if isinstance(source, bytes) else source
        table = pq.read_table(opened, columns=wanted)
        rows: list[dict[str, object]] = table.to_pylist()
    except (pa.ArrowException, OSError) as err:
        msg = "not a readable Parquet file"
        raise ParquetError(msg) from err
    # A dictionary-encoded column is judged by its value type.
    kinds = [
        (field.name, field.type.value_type if pa.types.is_dictionary(field.type) else field.type)
        for field in table.schema
    ]
    floats = frozenset(name for name, kind in kinds if pa.types.is_floating(kind))
    metadata: dict[bytes, bytes] = dict(table.schema.metadata or {})
    return ParquetData(list(table.column_names), floats, rows, metadata)
