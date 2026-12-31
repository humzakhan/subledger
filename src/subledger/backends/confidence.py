"""CPU correctness scoring for a frozen multiclass head in replay (SPEC-016 1.8)."""

import importlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol, runtime_checkable

from subledger.backends.local_cpu.train import Probabilistic, require_sklearn
from subledger.backends.registry import load_predictor
from subledger.core import ErrorCode, JsonValue, SubledgerError

__all__ = [
    "CorrectnessFit",
    "RankedPrediction",
    "fit_correctness",
    "load_ranked_predictor",
]


@dataclass(frozen=True, slots=True)
class RankedPrediction:
    labels: tuple[str, ...]  # at most five, best first
    confidence: float
    gap: float
    scores: tuple[float, ...] = ()  # the probability of each of `labels`

    @property
    def features(self) -> tuple[float, float]:
        return self.confidence, self.gap


@runtime_checkable
class _RankedPredictor(Protocol):
    def predict_ranked(
        self, inputs: Sequence[Mapping[str, JsonValue]]
    ) -> list[RankedPrediction]: ...


def load_ranked_predictor(artifact_dir: Path) -> _RankedPredictor:
    predictor = load_predictor(artifact_dir)
    if not isinstance(predictor, _RankedPredictor):
        raise SubledgerError(ErrorCode.E_VALIDATION, "The embedding head cannot rank labels.")
    return predictor


@dataclass(frozen=True, slots=True)
class CorrectnessFit:
    model: Probabilistic | None
    status: Literal["fitted", "insufficient_history", "insufficient_examples", "one_outcome"]
    correct: int = 0
    incorrect: int = 0

    def scores(self, predictions: Sequence[RankedPrediction]) -> list[float]:
        if self.model is None or not predictions:
            return [prediction.confidence for prediction in predictions]
        features = [prediction.features for prediction in predictions]
        probabilities = self.model.predict_proba(features)
        return probabilities[:, 1].tolist()  # the classes are [False, True]


def fit_correctness(examples: Sequence[tuple[RankedPrediction, bool]]) -> CorrectnessFit:
    """Fit the probability that the original top label is right."""
    correct = sum(outcome for _, outcome in examples)
    incorrect = len(examples) - correct
    if len(examples) < 2:  # noqa: PLR2004 - two distinct outcomes are required
        return CorrectnessFit(None, "insufficient_examples", correct, incorrect)
    if not correct or not incorrect:
        return CorrectnessFit(None, "one_outcome", correct, incorrect)
    require_sklearn()
    linear_model = importlib.import_module("sklearn.linear_model")
    model: Probabilistic = linear_model.LogisticRegression(
        alpha=1.0, fit_intercept=True, l1_ratio=0.0, solver="lbfgs", max_iter=200
    )
    model.fit([prediction.features for prediction, _ in examples], [ok for _, ok in examples])
    return CorrectnessFit(model, "fitted", correct, incorrect)
