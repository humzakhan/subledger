"""`pair_logreg`: logistic regression on the integer pair features, stored as JSON.

`sklearn` is imported inside the fit only. Prediction is plain Python.
"""

import importlib
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Final

from pydantic import BaseModel, ConfigDict

from subledger.backends.local_cpu.baselines import TrainRow
from subledger.backends.local_cpu.matching import FEATURES
from subledger.backends.local_cpu.train import require_sklearn
from subledger.backends.pairs import PAIR_LABELS
from subledger.core import (
    ErrorCode,
    JsonValue,
    SubledgerError,
    atomic_write_bytes,
    canonical_json,
)

if TYPE_CHECKING:
    from subledger.backends.local_cpu.train import Probabilistic

__all__ = ["PAIR_MODEL_FILE", "PairModel", "PairModelFile", "fit_pair_logreg"]

PAIR_MODEL_FILE: Final = "pair_logreg.json"
_MAX_ITER: Final = 1000


class PairModelFile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)

    features: list[str]
    mean: list[float]
    scale: list[float]
    coef: list[float]
    intercept: float


def _values(row: Mapping[str, JsonValue]) -> list[int]:
    features = row.get("features")
    found = [features.get(name) for name in FEATURES] if isinstance(features, dict) else []
    values = [value for value in found if type(value) is int]
    if len(values) != len(FEATURES):
        raise SubledgerError(ErrorCode.E_VALIDATION, "A pair needs its integer features.")
    return values


def fit_pair_logreg(rows: Sequence[TrainRow], out_dir: Path, seed: int) -> None:
    """Fit on standardised features. The train pairs need both answers."""
    require_sklearn()
    np = importlib.import_module("numpy")
    linear_model = importlib.import_module("sklearn.linear_model")
    matrix = np.array([_values(row) for row, _ in rows], dtype=np.float64)
    mean = matrix.mean(axis=0)
    scale = matrix.std(axis=0)
    scale[scale == 0] = 1.0
    model: Probabilistic = linear_model.LogisticRegression(
        solver="lbfgs", max_iter=_MAX_ITER, random_state=seed
    )
    model.fit((matrix - mean) / scale, np.array([label == PAIR_LABELS[0] for _, label in rows]))
    content = PairModelFile(
        features=list(FEATURES),
        mean=[float(value) for value in mean],
        scale=[float(value) for value in scale],
        coef=[float(value) for value in model.coef_[0]],
        intercept=float(model.intercept_[0]),
    )
    atomic_write_bytes(out_dir / PAIR_MODEL_FILE, canonical_json(content.model_dump()))


class PairModel:
    """The `Model` of a `pair_logreg` artifact: `yes` or `no` and its probability."""

    def __init__(self, data: PairModelFile) -> None:
        sizes = {len(data.mean), len(data.scale), len(data.coef)}
        if data.features != list(FEATURES) or sizes != {len(FEATURES)} or 0 in data.scale:
            raise SubledgerError(ErrorCode.E_VALIDATION, "The pair model is not valid.")
        self._data = data
        self.classes = list(PAIR_LABELS)

    def predict_one(self, row: Mapping[str, JsonValue]) -> tuple[str, float]:
        data = self._data
        total = data.intercept + math.fsum(
            coef * (value - mean) / scale
            for value, mean, scale, coef in zip(
                _values(row), data.mean, data.scale, data.coef, strict=True
            )
        )
        yes = 1 / (1 + math.exp(-max(-700.0, min(700.0, total))))
        return (PAIR_LABELS[0], yes) if yes >= 1 - yes else (PAIR_LABELS[1], 1 - yes)
