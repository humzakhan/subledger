"""CPU correctness fit on the signals of the dedicated reranker (SPEC-016 section 1.19)."""

import importlib
import math
from collections.abc import Sequence
from dataclasses import dataclass

from subledger.backends.local_cpu.train import Probabilistic, require_sklearn
from subledger.backends.prediction_evidence import PredictionEvidence

__all__ = ["EvidenceExample", "EvidenceFit", "fit_evidence"]

_MIN_MONTHS = 2
_MIN_ROWS = 50
_SEED = 1337

type EvidenceExample = tuple[PredictionEvidence, bool]  # the signals and "the label is right"


def _features(evidence: PredictionEvidence) -> tuple[float, ...] | None:
    """The seven features in the order of the spec, or None when one is missing."""
    prior = evidence.chosen_head_probability
    found = (
        None if prior is None or prior <= 0.0 else math.log(prior),
        evidence.chosen_log_yes,
        evidence.head_top_gap,
        evidence.final_margin,
        None if evidence.head_agrees is None else float(evidence.head_agrees),
        evidence.nearest_train_similarity,
        evidence.neighbour_agreement,
    )
    values = tuple(value for value in found if value is not None and math.isfinite(value))
    return values if len(values) == len(found) else None


def _all_features(signals: Sequence[PredictionEvidence]) -> list[tuple[float, ...]] | None:
    found = [values for signal in signals if (values := _features(signal)) is not None]
    return found if len(found) == len(signals) else None


@dataclass(frozen=True, slots=True)
class EvidenceFit:
    model: Probabilistic

    def scores(self, signals: Sequence[PredictionEvidence]) -> list[float] | None:
        """The probability that each label is right. None when a feature is missing."""
        features = _all_features(signals)
        if features is None:
            return None
        return self.model.predict_proba(features)[:, 1].tolist() if features else []


def fit_evidence(months: Sequence[Sequence[EvidenceExample]]) -> EvidenceFit | None:
    """Fit on the model-routed rows of the history months. None without enough support."""
    examples = [example for month in months for example in month]
    outcomes = [right for _, right in examples]
    if (
        sum(bool(month) for month in months) < _MIN_MONTHS
        or len(examples) < _MIN_ROWS
        or len(set(outcomes)) < 2  # noqa: PLR2004 - right and wrong
    ):
        return None
    features = _all_features([signal for signal, _ in examples])
    if features is None:
        return None
    require_sklearn()
    linear_model = importlib.import_module("sklearn.linear_model")
    # `alpha` is the inverse of `C`, so this is an L2 penalty with C=1.
    model: Probabilistic = linear_model.LogisticRegression(
        alpha=1.0,
        l1_ratio=0.0,
        fit_intercept=True,
        solver="lbfgs",
        max_iter=1000,
        random_state=_SEED,
    )
    model.fit(features, outcomes)
    return EvidenceFit(model)
