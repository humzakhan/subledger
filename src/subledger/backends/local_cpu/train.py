"""Training for the four `local-cpu` methods. `sklearn` is imported inside the fit only."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from subledger.backends.local_cpu.baselines import TrainRow

__all__ = ["TfidfParams", "fit_tfidf"]


@dataclass(frozen=True, slots=True)
class TfidfParams:
    n_features_log2: int = 16
    ngram_max: int = 2
    c_milli: int = 1000
    max_iter: int = 200


def fit_tfidf(
    rows: Sequence[TrainRow],
    text_fields: Sequence[str],
    out_dir: Path,
    params: TfidfParams,
    seed: int,
) -> None:
    """Fit TF-IDF and logistic regression; write `weights.safetensors` and `featurizer.json`."""
    raise NotImplementedError
