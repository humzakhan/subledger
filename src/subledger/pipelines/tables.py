"""The tables of a run: the match flag of pairs and the Parquet file of each table step."""

import json
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path

from subledger.backends.links import pair
from subledger.backends.predictions import DevPrediction, write_dev_predictions
from subledger.core.fsio import atomic_write_bytes
from subledger.core.ids import canonical_json, sha256_bytes, sha256_file
from subledger.core.types import JsonValue
from subledger.pipelines.types import (
    LABELLED_ROWS,
    LINKS,
    PAIRS,
    ROWS,
    SCORES,
    Record,
    Table,
)
from subledger.storage.parquet import parquet_bytes

__all__ = ["flagged", "write_table"]


def flagged(table: Table, truth: Mapping[str, str | None]) -> Table:
    """Add the match flag to each pair, from the case's own links (SPEC-015 section 1.7)."""
    records: list[Record] = []
    for record in table.records:
        links = {pair(a, b) for a, b in json.loads(truth[record.row_id] or "[]")}
        pairs = record.values["pairs"]
        assert isinstance(pairs, list)  # noqa: S101 - written by a pair block
        found: list[JsonValue] = []
        for item in pairs:
            assert isinstance(item, dict)  # noqa: S101 - written by a pair block
            is_link = pair(str(item["first"]), str(item["second"])) in links
            found.append({**item, "match": "yes" if is_link else "no"})
        records.append(replace(record, values={**record.values, "pairs": found}))
    return replace(table, records=tuple(records))


def _match_table(kind: str, records: tuple[Record, ...]) -> bytes:
    """One row for each pair or score, and for each case. Scores are JSON text."""
    if kind in (LINKS, ROWS, LABELLED_ROWS):  # a case is kept as JSON
        columns = ("row_id", "output_json")
        rows = [
            {"row_id": r.row_id, "output_json": canonical_json(dict(r.values)).decode()}
            for r in records
        ]
    else:
        detail = (
            ("features_json", "first_text", "second_text") if kind == PAIRS else ("score_json",)
        )
        columns = ("row_id", "first", "second", *detail)
        rows: list[dict[str, str]] = []
        for record in records:
            pairs = record.values["pairs"]
            assert isinstance(pairs, list)  # noqa: S101 - written by a pair block
            for item in pairs:
                assert isinstance(item, dict)  # noqa: S101 - written by a pair block
                row = {"row_id": record.row_id}
                for name in columns[1:]:
                    source = item[name.removesuffix("_json")]
                    is_json = name.endswith("_json")
                    row[name] = canonical_json(source).decode() if is_json else str(source)
                rows.append(row)
    return parquet_bytes(dict.fromkeys(columns, "string"), rows, required=True)


def write_table(path: Path, kind: str, table: Table) -> str:
    """Write the file of a table output of type `kind`, and return its hash."""
    if kind in (PAIRS, SCORES, LINKS, ROWS, LABELLED_ROWS):
        content = _match_table(kind, table.records)
        atomic_write_bytes(path, content)
        return sha256_bytes(content)
    write_dev_predictions(  # the same columns, here for the train and dev rows
        path,
        [
            DevPrediction(r.row_id, str(r.values["label"]), float(str(r.values["confidence"])))
            for r in table.records
        ],
    )
    return sha256_file(path)
