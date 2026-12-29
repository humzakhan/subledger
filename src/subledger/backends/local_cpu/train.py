"""The TF-IDF fit. `sklearn` and `scipy` are imported inside `fit_tfidf` only."""

import importlib
import math
import os
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Final, Protocol

from pydantic import BaseModel, ConfigDict

from subledger.backends.local_cpu.baselines import TrainRow
from subledger.backends.local_cpu.featurizer import InputSettings, apply_idf, hashed_row
from subledger.core import ErrorCode, SubledgerError, atomic_write_bytes, canonical_json

if TYPE_CHECKING:
    import numpy as np
    from numpy.typing import NDArray

__all__ = [
    "FEATURIZER_FILE",
    "WEIGHTS_FILE",
    "FeaturizerFile",
    "Probabilistic",
    "TfidfFit",
    "TfidfParams",
    "fit_tfidf",
    "require_sklearn",
]

WEIGHTS_FILE: Final = "weights.safetensors"
FEATURIZER_FILE: Final = "featurizer.json"
_THREAD_VARIABLES = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
_BINARY = 2


class FeaturizerFile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    n_features_log2: int
    ngram_max: int
    text_fields: list[str]
    classes: list[str]  # the fitted class order
    # SPEC-017 section 1.1. None means off and is not written, so a default file is unchanged.
    char_ngram_min: int | None = None
    char_ngram_max: int | None = None
    keep_accents: int | None = None
    money_field: str | None = None
    date_field: str | None = None

    def input_settings(self) -> InputSettings:
        return InputSettings(
            self.char_ngram_min or 0,
            self.char_ngram_max or 0,
            self.keep_accents or 0,
            self.money_field,
            self.date_field,
        )


@dataclass(frozen=True, slots=True)
class TfidfParams:
    n_features_log2: int = 16
    ngram_max: int = 2
    c_milli: int = 1000
    max_iter: int = 200
    inputs: InputSettings = field(default_factory=InputSettings)


class Probabilistic(Protocol):
    """The part of the fitted sklearn model that is used."""

    @property
    def classes_(self) -> "NDArray[np.str_]": ...

    @property
    def coef_(self) -> "NDArray[np.float64]": ...

    @property
    def intercept_(self) -> "NDArray[np.float64]": ...

    def fit(self, X: object, y: object) -> object: ...  # noqa: N803 - sklearn's name

    def predict_proba(self, X: object) -> "NDArray[np.float64]": ...  # noqa: N803


@dataclass(frozen=True, slots=True)
class TfidfFit:
    """The fitted model, kept so a test can compare it with the exported weights."""

    model: Probabilistic
    idf: "NDArray[np.float32]"


def require_sklearn() -> None:
    """Import sklearn, or raise `E_BACKEND_UNAVAILABLE` with the install hint.

    Single-thread math is set first, before the numeric libraries load (REQ-009-12).
    """
    os.environ.update(dict.fromkeys(_THREAD_VARIABLES, "1"))
    try:
        importlib.import_module("sklearn")
        importlib.import_module("sklearn.linear_model")
    except ImportError as err:
        raise SubledgerError(
            ErrorCode.E_BACKEND_UNAVAILABLE,
            "The train extra is not installed.",
            'pip install "subledger[train]"',
        ) from err


def fit_tfidf(
    rows: Sequence[TrainRow],
    text_fields: Sequence[str],
    out_dir: Path,
    params: TfidfParams,
    seed: int,
) -> TfidfFit:
    """Fit TF-IDF and logistic regression; write `weights.safetensors` and `featurizer.json`."""
    require_sklearn()
    np = importlib.import_module("numpy")
    sparse = importlib.import_module("scipy.sparse")
    linear_model = importlib.import_module("sklearn.linear_model")
    safetensors = importlib.import_module("safetensors.numpy")

    n_features = 1 << params.n_features_log2
    counts = [
        hashed_row(
            row,
            text_fields,
            n_features_log2=params.n_features_log2,
            ngram_max=params.ngram_max,
            inputs=params.inputs,
        )
        for row, _ in rows
    ]
    # IDF over the train rows only: `rows` is the train split.
    df = np.zeros(n_features, dtype=np.int64)
    for vector in counts:
        df[list(vector)] += 1
    n_docs = len(rows)
    smooth = [math.log((1 + n_docs) / (1 + int(n))) + 1 for n in df]
    # float32 before the fit, so training and the predictor apply identical weights.
    idf = np.array(smooth, dtype=np.float32)

    data: list[float] = []
    columns: list[int] = []
    starts = [0]
    for vector in counts:
        weighted = apply_idf(vector, idf)
        columns.extend(weighted)
        data.extend(weighted.values())
        starts.append(len(columns))
    matrix = sparse.csr_matrix(
        (data, columns, starts), shape=(n_docs, n_features), dtype=np.float64
    )

    model: Probabilistic = linear_model.LogisticRegression(
        solver="lbfgs", alpha=1000 / params.c_milli, max_iter=params.max_iter, random_state=seed
    )
    model.fit(matrix, np.array([label for _, label in rows]))
    classes = [str(label) for label in model.classes_]
    coef = model.coef_
    intercept = model.intercept_
    if len(classes) == _BINARY:
        # sklearn fits one weight vector for two classes; a zero row keeps softmax = sigmoid(z).
        coef = np.vstack([np.zeros_like(coef[0]), coef[0]])
        intercept = np.array([0.0, intercept[0]])

    safetensors.save_file(
        {
            "coef": np.ascontiguousarray(coef, dtype=np.float32),
            "intercept": np.ascontiguousarray(intercept, dtype=np.float32),
            "idf": idf,
        },
        out_dir / WEIGHTS_FILE,
    )
    featurizer = FeaturizerFile(
        n_features_log2=params.n_features_log2,
        ngram_max=params.ngram_max,
        text_fields=list(text_fields),
        classes=classes,
        char_ngram_min=params.inputs.char_ngram_min or None,
        char_ngram_max=params.inputs.char_ngram_max if params.inputs.char_ngram_min else None,
        keep_accents=params.inputs.keep_accents or None,
        money_field=params.inputs.money_field or None,
        date_field=params.inputs.date_field or None,
    )
    atomic_write_bytes(
        out_dir / FEATURIZER_FILE, canonical_json(featurizer.model_dump(exclude_none=True))
    )
    return TfidfFit(model, idf)
