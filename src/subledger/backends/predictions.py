"""`dev_predictions.parquet`: columns `row_id`, `predicted_json`, `confidence`; dev rows only.

`predicted_json` is the canonical JSON of the predictor output without the confidence:
`{"label":"<label>"}`.
"""

import importlib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from pydantic import BaseModel, ConfigDict

from subledger.core import canonical_json

__all__ = [
    "DEV_PREDICTIONS_FILE",
    "DevPrediction",
    "read_dev_predictions",
    "write_dev_predictions",
]

DEV_PREDICTIONS_FILE: Final = "dev_predictions.parquet"


class _Predicted(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    label: str


@dataclass(frozen=True, slots=True)
class DevPrediction:
    row_id: str
    label: str
    confidence: float


def write_dev_predictions(path: Path, rows: Sequence[DevPrediction]) -> None:
    """Write the rows sorted by `row_id`."""
    # importlib keeps pyarrow lazy; it ships no type information.
    pa = importlib.import_module("pyarrow")
    parquet = importlib.import_module("pyarrow.parquet")
    ordered = sorted(rows, key=lambda row: row.row_id)
    predicted = [canonical_json({"label": row.label}).decode() for row in ordered]
    table = pa.table(
        {
            "row_id": pa.array([row.row_id for row in ordered], pa.string()),
            "predicted_json": pa.array(predicted, pa.string()),
            "confidence": pa.array([row.confidence for row in ordered], pa.float64()),
        }
    )
    parquet.write_table(table, path)


def read_dev_predictions(path: Path) -> list[DevPrediction]:
    """Read the file, ordered by `row_id`."""
    parquet = importlib.import_module("pyarrow.parquet")
    records: list[dict[str, str | float]] = parquet.read_table(path, use_threads=False).to_pylist()
    rows = [
        DevPrediction(
            row_id=str(record["row_id"]),
            label=_Predicted.model_validate_json(str(record["predicted_json"])).label,
            confidence=float(record["confidence"]),
        )
        for record in records
    ]
    return sorted(rows, key=lambda row: row.row_id)
