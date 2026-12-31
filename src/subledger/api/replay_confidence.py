"""Fit, tune and apply replay confidence without changing the ordinary model artifact."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from subledger.backends.confidence import (
    CorrectnessFit,
    RankedPrediction,
    fit_correctness,
    load_ranked_predictor,
)
from subledger.backends.lookup_first import (
    LOOKUP_CONFIDENCE,
    LOOKUP_FIRST,
    PAYEE_LOOKUP,
    lookup_first_dev,
    route_lookup,
)
from subledger.backends.registry import load_predictor
from subledger.backends.threshold import load_decision, select_threshold
from subledger.core import JsonValue
from subledger.storage.parquet import ColumnKind

__all__ = [
    "CONFIDENCE_COLUMNS",
    "ConfidencePrediction",
    "confidence_counts",
    "fit_window",
    "predict_window",
    "rank_fallback",
    "tune_threshold",
]

CONFIDENCE_COLUMNS: dict[str, ColumnKind] = {
    "raw_confidence": "string",
    "probability_gap": "string",
    "route": "string",
    "threshold": "string",
    "fit_status": "string",
    "fit_correct": "int64",
    "fit_incorrect": "int64",
    "top3_correct": "int64",
    "top5_correct": "int64",
}


@dataclass(frozen=True, slots=True)
class ConfidencePrediction:
    label: str
    confidence: float
    ranked: RankedPrediction | None

    def diagnostics(
        self, truth: str, fit: CorrectnessFit, threshold: float | None
    ) -> dict[str, object]:
        ranked = self.ranked
        return {
            "raw_confidence": repr(LOOKUP_CONFIDENCE if ranked is None else ranked.confidence),
            "probability_gap": None if ranked is None else repr(ranked.gap),
            "route": "lookup" if ranked is None else "model",
            "threshold": None if threshold is None else repr(threshold),
            "fit_status": fit.status,
            "fit_correct": fit.correct,
            "fit_incorrect": fit.incorrect,
            "top3_correct": None if ranked is None else int(truth in ranked.labels[:3]),
            "top5_correct": None if ranked is None else int(truth in ranked.labels),
        }


def rank_fallback(
    artifacts: Path, model: str, inputs: Sequence[Mapping[str, JsonValue]]
) -> tuple[list[dict[str, JsonValue]], dict[int, RankedPrediction]]:
    """Return the lookup answers and, by position, the ranked answer of each base-routed row."""
    lookup = artifacts / PAYEE_LOOKUP
    outputs, rest = route_lookup(inputs, load_predictor(lookup), load_decision(lookup).threshold)
    if not rest:
        return outputs, {}
    ranked = load_ranked_predictor(artifacts / model).predict_ranked([inputs[i] for i in rest])
    return outputs, dict(zip(rest, ranked, strict=True))


def fit_window(
    artifacts: Path, model: str, inputs: Sequence[Mapping[str, JsonValue]], truths: Sequence[str]
) -> CorrectnessFit:
    """Fit only on base-routed predictions of the reserved inner month."""
    _, ranked = rank_fallback(artifacts, model, inputs)
    examples = [(answer, answer.labels[0] == truths[i]) for i, answer in ranked.items()]
    return fit_correctness(examples)


def tune_threshold(
    artifacts: Path, model: str, dev_path: Path, limit: str, fit: CorrectnessFit
) -> float | None:
    """Select the combined threshold on every outer tune row, using canonical labels and routes."""
    if fit.model is None:
        return load_decision(artifacts / LOOKUP_FIRST).threshold
    model_dir = artifacts / model
    dev = lookup_first_dev(artifacts / PAYEE_LOOKUP, model_dir, dev_path)
    # Use the same ordered batch used to produce the original model's dev predictions.
    ranked = load_ranked_predictor(model_dir).predict_ranked([row.inputs for row, _, _ in dev])
    fallback = [
        replace(answer, confidence=original.confidence)
        for (_, original, lookup), answer in zip(dev, ranked, strict=True)
        if not lookup
    ]
    scores = iter(fit.scores(fallback))
    outcomes = [
        (original.confidence if lookup else next(scores), original.label == row.label)
        for row, original, lookup in dev
    ]
    return select_threshold(outcomes, limit)


def predict_window(
    artifacts: Path, model: str, inputs: Sequence[Mapping[str, JsonValue]], fit: CorrectnessFit
) -> list[ConfidencePrediction]:
    outputs, ranked = rank_fallback(artifacts, model, inputs)
    predictions = [
        ConfidencePrediction(str(output["label"]), LOOKUP_CONFIDENCE, None) for output in outputs
    ]
    scores = fit.scores(list(ranked.values()))
    for (index, answer), confidence in zip(ranked.items(), scores, strict=True):
        predictions[index] = ConfidencePrediction(answer.labels[0], confidence, answer)
    return predictions


def confidence_counts(rows: Sequence[Mapping[str, object]]) -> list[dict[str, object]]:
    """Derive local per-window counts from the same checkpoints used on resume."""
    groups: dict[tuple[object, object, object], list[Mapping[str, object]]] = {}
    for row in rows:
        if "fit_status" in row:
            groups.setdefault((row["entry"], row["seed"], row["month"]), []).append(row)
    return [
        {
            "entry": entry,
            "seed": seed,
            "month": month,
            "fit_status": items[0]["fit_status"],
            "fit_correct": items[0]["fit_correct"],
            "fit_incorrect": items[0]["fit_incorrect"],
            "lookup_rows": sum(row["route"] == "lookup" for row in items),
            "model_rows": sum(row["route"] == "model" for row in items),
            "top3_correct": sum(row["top3_correct"] == 1 for row in items),
            "top5_correct": sum(row["top5_correct"] == 1 for row in items),
        }
        for (entry, seed, month), items in groups.items()
    ]
