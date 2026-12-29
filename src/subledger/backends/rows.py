"""Read a train or dev Parquet file (SPEC-006 1.7 columns: row_id, input_json, label_json)."""

import importlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from pydantic import JsonValue, TypeAdapter, ValidationError

from subledger.core import ErrorCode, SubledgerError

__all__ = ["LabelledRow", "read_rows"]

_OBJECT = TypeAdapter(dict[str, JsonValue])


@dataclass(frozen=True, slots=True)
class LabelledRow:
    row_id: str
    inputs: Mapping[str, JsonValue]
    label: str


def read_rows(source: Path | bytes, label_field: str, labels: Sequence[str]) -> list[LabelledRow]:
    """Return the rows ordered by `row_id`. Every label must be one of `labels`."""
    parquet = importlib.import_module("pyarrow.parquet")
    columns = ["row_id", "input_json", "label_json"]
    records: list[dict[str, str]] = parquet.read_table(
        BytesIO(source) if isinstance(source, bytes) else source,
        columns=columns,
        use_threads=False,
    ).to_pylist()
    rows: list[LabelledRow] = []
    for record in sorted(records, key=lambda item: item["row_id"]):
        try:
            inputs = _OBJECT.validate_json(record["input_json"])
            label = _OBJECT.validate_json(record["label_json"]).get(label_field)
        except ValidationError as err:
            raise SubledgerError(ErrorCode.E_VALIDATION, "A row is not a JSON object.") from err
        if not isinstance(label, str) or label not in labels:
            raise SubledgerError(ErrorCode.E_VALIDATION, "A row label is not in the label set.")
        rows.append(LabelledRow(record["row_id"], inputs, label))
    return rows
