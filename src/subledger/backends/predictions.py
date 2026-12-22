"""`dev_predictions.parquet`: columns `row_id`, `predicted_json`, `confidence`; dev rows only.

`predicted_json` is the canonical JSON of the predictor output without the confidence:
`{"label":"<label>"}`.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

__all__ = [
    "DEV_PREDICTIONS_FILE",
    "DevPrediction",
    "read_dev_predictions",
    "write_dev_predictions",
]

DEV_PREDICTIONS_FILE: Final = "dev_predictions.parquet"


@dataclass(frozen=True, slots=True)
class DevPrediction:
    row_id: str
    label: str
    confidence: float


def write_dev_predictions(path: Path, rows: Sequence[DevPrediction]) -> None:
    """Write the rows sorted by `row_id`."""
    raise NotImplementedError


def read_dev_predictions(path: Path) -> list[DevPrediction]:
    """Read the file, ordered by `row_id`."""
    raise NotImplementedError
