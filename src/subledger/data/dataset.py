"""Rows of a dataset version and the three files of its directory (SPEC-006 section 1.5)."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from subledger.core.fsio import atomic_write_bytes
from subledger.core.ids import canonical_json, content_id, sha256_bytes
from subledger.core.types import JsonValue

__all__ = [
    "DatasetRecord",
    "Quarantined",
    "make_record",
    "parquet_bytes",
    "write_dataset_files",
]


@dataclass(frozen=True, slots=True)
class DatasetRecord:
    """One accepted row."""

    row_id: str
    split: str
    input: dict[str, JsonValue]
    label: dict[str, JsonValue]
    input_hash: str
    label_hash: str
    group_key: str
    source_row: int


@dataclass(frozen=True, slots=True)
class Quarantined:
    """A rejected row: a number, a reason and a property name. Never a value."""

    source_row: int
    reason_code: str
    field: str | None


def make_record(
    input_obj: dict[str, JsonValue],
    label: dict[str, JsonValue],
    *,
    split: str,
    group_by: Sequence[str],
    source_row: int,
) -> DatasetRecord:
    """Compute the content ids and the group key of a row (SPEC-006 sections 1.1 and 1.3)."""
    input_hash = content_id("in", input_obj)
    label_hash = content_id("lb", label)
    group_key = input_hash
    if group_by:
        group_key = content_id("gr", [input_obj.get(name) for name in group_by])
    return DatasetRecord(
        row_id=content_id("row", {"i": input_hash, "l": label_hash}),
        split=split,
        input=input_obj,
        label=label,
        input_hash=input_hash,
        label_hash=label_hash,
        group_key=group_key,
        source_row=source_row,
    )


def parquet_bytes(columns: dict[str, pa.DataType], rows: Sequence[dict[str, object]]) -> bytes:
    """Return a Parquet file with exactly these columns, in this order."""
    schema = pa.schema(list(columns.items()))
    table = pa.Table.from_pylist(list(rows), schema=schema)  # pyright: ignore[reportUnknownMemberType] - pyarrow has no stubs
    sink = pa.BufferOutputStream()
    pq.write_table(table, sink)  # pyright: ignore[reportUnknownMemberType] - pyarrow has no stubs
    return sink.getvalue().to_pybytes()


def _json_text(value: dict[str, JsonValue]) -> str:
    return canonical_json(value).decode("utf-8")


def write_dataset_files(
    directory: Path,
    records: Sequence[DatasetRecord],
    quarantine: Sequence[Quarantined],
    manifest: dict[str, JsonValue],
) -> None:
    """Write the visible rows, the quarantine list and the manifest (last).

    `records` must hold train and dev rows only. The manifest gains `rows_sha256` and
    `partition_hashes`.
    """
    if any(record.split not in {"train", "dev"} for record in records):
        msg = "only train and dev rows may be written to the project"
        raise ValueError(msg)
    ordered = sorted(records, key=lambda record: record.row_id)
    text = pa.string()
    rows = parquet_bytes(
        {
            "row_id": text,
            "split": text,
            "input_json": text,
            "label_json": text,
            "input_hash": text,
            "label_hash": text,
            "group_key": text,
            "source_row": pa.int64(),
        },
        [
            {
                "row_id": r.row_id,
                "split": r.split,
                "input_json": _json_text(r.input),
                "label_json": _json_text(r.label),
                "input_hash": r.input_hash,
                "label_hash": r.label_hash,
                "group_key": r.group_key,
                "source_row": r.source_row,
            }
            for r in ordered
        ],
    )
    rejected = parquet_bytes(
        {"source_row": pa.int64(), "reason_code": text, "field": text},
        [
            {"source_row": q.source_row, "reason_code": q.reason_code, "field": q.field}
            for q in sorted(quarantine, key=lambda q: q.source_row)
        ],
    )
    hashes: dict[str, JsonValue] = {
        name: content_id("ph", [r.row_id for r in ordered if r.split == name])
        for name in ("train", "dev")
    }
    full = {**manifest, "rows_sha256": sha256_bytes(rows), "partition_hashes": hashes}
    directory.mkdir(parents=True, exist_ok=True)
    atomic_write_bytes(directory / "rows.parquet", rows)
    atomic_write_bytes(directory / "quarantine.parquet", rejected)
    atomic_write_bytes(directory / "manifest.json", canonical_json(full))
