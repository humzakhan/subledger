"""Fit, tune and apply the replay category rerank (SPEC-016 1.9)."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from subledger.api.replay_confidence import rank_fallback
from subledger.backends.confidence import RankedPrediction, load_ranked_predictor
from subledger.backends.lookup_first import (
    LOOKUP_CONFIDENCE,
    LOOKUP_FIRST,
    PAYEE_LOOKUP,
    lookup_first_dev,
)
from subledger.backends.rerank import ExampleIndex, RerankFit, fit_rerank
from subledger.backends.threshold import load_decision, select_threshold
from subledger.core import JsonValue
from subledger.storage.parquet import ColumnKind

__all__ = [
    "RERANK_COLUMNS",
    "RerankPrediction",
    "fit_rerank_window",
    "predict_rerank_window",
    "rerank_counts",
    "tune_rerank_threshold",
]

RERANK_COLUMNS: dict[str, ColumnKind] = {
    "route": "string",
    "threshold": "string",
    "rerank_status": "string",
    "rerank_top1_right": "int64",
    "rerank_top1_wrong": "int64",
    "rerank_outside": "int64",
    "original_label": "string",
    "original_confidence": "string",
    "original_correct": "int64",
    "reranked_correct": "int64",
    "top3_correct": "int64",
    "top5_correct": "int64",
}


@dataclass(frozen=True, slots=True)
class RerankPrediction:
    label: str
    confidence: float
    answer: RankedPrediction | None  # none when the lookup answered

    def diagnostics(self, truth: str, fit: RerankFit, threshold: float | None) -> dict[str, object]:
        """The route is explicit: a model confidence can be 1.0, as a lookup answer is."""
        answer = self.answer
        return {
            "route": "lookup" if answer is None else "model",
            "threshold": None if threshold is None else repr(threshold),
            "rerank_status": fit.status,
            "rerank_top1_right": fit.top1_right,
            "rerank_top1_wrong": fit.top1_wrong,
            "rerank_outside": fit.outside,
            "original_label": self.label if answer is None else answer.labels[0],
            "original_confidence": repr(LOOKUP_CONFIDENCE if answer is None else answer.confidence),
            "original_correct": int((self.label if answer is None else answer.labels[0]) == truth),
            "reranked_correct": int(self.label == truth),
            "top3_correct": None if answer is None else int(truth in answer.labels[:3]),
            "top5_correct": None if answer is None else int(truth in answer.labels),
        }


def _reranked(
    fit: RerankFit,
    index: ExampleIndex,
    inputs: Sequence[Mapping[str, JsonValue]],
    answers: Sequence[RankedPrediction],
) -> list[tuple[str, float]]:
    if fit.weights is None or not answers:
        return [(answer.labels[0], answer.confidence) for answer in answers]
    features = index.features(inputs, answers)
    return [fit.rerank(answer, found) for answer, found in zip(answers, features, strict=True)]


def fit_rerank_window(
    artifacts: Path,
    model: str,
    index: ExampleIndex,
    inputs: Sequence[Mapping[str, JsonValue]],
    truths: Sequence[str],
) -> RerankFit:
    """Fit on the base-routed rows of the reserved inner month. `index` holds earlier rows."""
    _, ranked = rank_fallback(artifacts, model, inputs)
    if not ranked:
        return fit_rerank([])
    features = index.features([inputs[i] for i in ranked], list(ranked.values()))
    return fit_rerank(
        [
            (found, answer.labels.index(truths[i]) if truths[i] in answer.labels else None)
            for (i, answer), found in zip(ranked.items(), features, strict=True)
        ]
    )


def tune_rerank_threshold(  # noqa: PLR0913, PLR0917 - the parts of one threshold
    artifacts: Path,
    model: str,
    dev_path: Path,
    limit: str,
    fit: RerankFit,
    index: ExampleIndex,
) -> float | None:
    """Choose the combined threshold on every outer tune row, by the route of each row."""
    if fit.weights is None:
        return load_decision(artifacts / LOOKUP_FIRST).threshold
    model_dir = artifacts / model
    dev = lookup_first_dev(artifacts / PAYEE_LOOKUP, model_dir, dev_path)
    # Use the same ordered batch used to produce the original model's dev predictions.
    ranked = load_ranked_predictor(model_dir).predict_ranked([row.inputs for row, _, _ in dev])
    routed = [(row, answer) for (row, _, lookup), answer in zip(dev, ranked, strict=True)
              if not lookup]  # fmt: skip
    answers = iter(_reranked(fit, index, [row.inputs for row, _ in routed], [a for _, a in routed]))
    outcomes: list[tuple[float, bool]] = []
    for row, original, lookup in dev:
        label, confidence = (original.label, original.confidence) if lookup else next(answers)
        outcomes.append((confidence, label == row.label))
    return select_threshold(outcomes, limit)


def predict_rerank_window(
    artifacts: Path,
    model: str,
    inputs: Sequence[Mapping[str, JsonValue]],
    fit: RerankFit,
    index: ExampleIndex,
) -> list[RerankPrediction]:
    outputs, ranked = rank_fallback(artifacts, model, inputs)
    predictions = [
        RerankPrediction(str(output["label"]), LOOKUP_CONFIDENCE, None) for output in outputs
    ]
    chosen = _reranked(fit, index, [inputs[i] for i in ranked], list(ranked.values()))
    for (i, answer), (label, confidence) in zip(ranked.items(), chosen, strict=True):
        predictions[i] = RerankPrediction(label, confidence, answer)
    return predictions


def _sums(rows: Sequence[Mapping[str, object]]) -> dict[str, object]:
    """Counts of the model-routed rows, filed or not."""
    model = [row for row in rows if row["route"] == "model"]
    return {
        "lookup_rows": len(rows) - len(model),
        "model_rows": len(model),
        "reranked_rows": sum(row["rerank_status"] == "fitted" for row in model),
        "top1_correct_before": sum(row["original_correct"] == 1 for row in model),
        "top1_correct_after": sum(row["reranked_correct"] == 1 for row in model),
        "wrong_to_right": sum(
            row["original_correct"] == 0 and row["reranked_correct"] == 1 for row in model
        ),
        "right_to_wrong": sum(
            row["original_correct"] == 1 and row["reranked_correct"] == 0 for row in model
        ),
        "changed_labels": sum(row["label"] != row["original_label"] for row in model),
        "top3_correct": sum(row["top3_correct"] == 1 for row in model),
        "top5_correct": sum(row["top5_correct"] == 1 for row in model),
    }


def rerank_counts(rows: Sequence[Mapping[str, object]]) -> dict[str, object]:
    """Counts per window and per entry and seed, from the checkpoints used on resume."""
    windows: dict[tuple[object, object, object], list[Mapping[str, object]]] = {}
    for row in rows:
        if "rerank_status" in row and row["rerank_status"] is not None:
            windows.setdefault((row["entry"], row["seed"], row["month"]), []).append(row)
    found = [
        {
            "entry": entry,
            "seed": seed,
            "month": month,
            "status": items[0]["rerank_status"],
            "fit_top1_right": items[0]["rerank_top1_right"],
            "fit_top1_wrong": items[0]["rerank_top1_wrong"],
            "fit_outside_shortlist": items[0]["rerank_outside"],
            **_sums(items),
        }
        for (entry, seed, month), items in windows.items()
    ]
    totals: dict[tuple[object, object], list[Mapping[str, object]]] = {}
    for (entry, seed, _), items in windows.items():
        totals.setdefault((entry, seed), []).extend(items)
    return {
        "windows": found,
        "totals": [
            {
                "entry": entry,
                "seed": seed,
                "windows_reranked": sum(
                    w["status"] == "fitted" and (w["entry"], w["seed"]) == (entry, seed)
                    for w in found
                ),
                "windows_fallback": sum(
                    w["status"] != "fitted" and (w["entry"], w["seed"]) == (entry, seed)
                    for w in found
                ),
                **_sums(items),
            }
            for (entry, seed), items in totals.items()
        ],
    }
