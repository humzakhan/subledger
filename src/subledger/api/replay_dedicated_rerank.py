"""The dedicated reranker in a lookup-first monthly replay window."""

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from subledger.api.batch import RunEntry
from subledger.api.replay_prediction_evidence import WindowPredictionEvidence
from subledger.api.replay_rerank import RerankPrediction
from subledger.api.run import Prepared
from subledger.backends.dedicated_rerank import (
    ENCODER_ID,
    RERANKER_ID,
    WindowEvidence,
    score_window,
)
from subledger.backends.lookup_first import (
    LOOKUP_CONFIDENCE,
    LOOKUP_FIRST,
    PAYEE_LOOKUP,
    lookup_first_dev,
    route_lookup,
)
from subledger.backends.prediction_evidence import PredictionEvidence
from subledger.backends.registry import load_predictor
from subledger.backends.rows import LabelledRow
from subledger.backends.threshold import decide, load_decision, select_threshold
from subledger.backends.torch_common.weights import ModelSource
from subledger.core import ErrorCode, JsonValue, SubledgerError
from subledger.hardware.detect import detect_hardware
from subledger.hardware.fit import fits
from subledger.registry.loader import load_registry
from subledger.registry.models import ModelEntry, ModelKind
from subledger.storage.parquet import ColumnKind

__all__ = ["DEDICATED_COLUMNS", "plan_dedicated_reranker", "predict_dedicated_window"]

DEDICATED_COLUMNS: dict[str, ColumnKind] = {"route": "string", "threshold": "string"}


def plan_dedicated_reranker(entry: RunEntry, ready: Prepared) -> ModelEntry:
    """Preflight the second CUDA model before training or loading any inputs."""
    if entry.rung != ENCODER_ID:
        raise SubledgerError(
            ErrorCode.E_VALIDATION, "The dedicated reranker needs the 4B embedding benchmark."
        )
    reranker = load_registry().resolve_for_job(RERANKER_ID)
    if reranker.kind is not ModelKind.RERANKER or ready.spec.shape not in reranker.shapes:
        raise SubledgerError(ErrorCode.E_VALIDATION, "The replay model is not a Classify reranker.")
    hardware = detect_hardware()
    limits = ready.spec.limits
    fp16_mb = reranker.memory_mb["fp16"]
    if (
        hardware.accelerator != "cuda"
        or not fits(reranker, "fp16", hardware).fits
        or (reranker.params_total or 0) > limits.max_params
        or (limits.max_memory_mb is not None and fp16_mb > limits.max_memory_mb)
    ):
        raise SubledgerError(
            ErrorCode.E_BACKEND_UNAVAILABLE, "The dedicated FP16 reranker does not fit."
        )
    ModelSource().present(reranker)
    return reranker


def predict_dedicated_window(  # noqa: PLR0913, PLR0917 - one replay window
    model_dir: Path,
    dev_path: Path,
    limit: str,
    reranker: ModelEntry,
    train: Sequence[LabelledRow],
    test: Sequence[Mapping[str, JsonValue]],
    text_fields: Sequence[str],
    *,
    capture: Callable[[WindowPredictionEvidence], None] | None = None,
) -> tuple[list[RerankPrediction], float | None, list[dict[str, object]]]:
    """Keep lookup answers and choose the dedicated model cut using eligible tune rows."""
    lookup = model_dir.parent / PAYEE_LOOKUP
    lookup_cut = load_decision(model_dir.parent / LOOKUP_FIRST).threshold
    lookup_filed = decide(LOOKUP_CONFIDENCE, lookup_cut)
    dev = lookup_first_dev(lookup, model_dir, dev_path)
    outputs, rest = route_lookup(test, load_predictor(lookup), load_decision(lookup).threshold)
    results = [RerankPrediction(str(item["label"]), LOOKUP_CONFIDENCE, None) for item in outputs]
    signals: list[PredictionEvidence] | None = [] if capture is not None else None

    tune = [row for row, _, by_lookup in dev if not by_lookup]
    eligible = [
        (p.confidence, p.label == row.label) for row, p, by_lookup in dev
        if by_lookup and lookup_filed
    ]  # fmt: skip
    if tune or rest:
        work = WindowEvidence(
            model_dir, text_fields, [row.inputs for row in train], [row.label for row in train],
            [row.inputs for row in tune], [test[i] for i in rest], signals,
        )  # fmt: skip
        reranked = iter(score_window(work.prepare, reranker))
        for row in tune:
            _, label, confidence = next(reranked)
            eligible.append((confidence, label == row.label))
        for position, (answer, label, confidence) in zip(rest, reranked, strict=True):
            results[position] = RerankPrediction(label, confidence, answer)
    threshold = select_threshold(eligible, limit)
    extras: list[dict[str, object]] = [
        {
            "route": "lookup" if result.answer is None else "model",
            "threshold": _threshold_text(lookup_cut if result.answer is None else threshold),
            "filed": int(
                lookup_filed if result.answer is None else decide(result.confidence, threshold)
            ),
        }
        for result in results
    ]
    if capture is not None and signals is not None:
        if len(signals) != len(tune) + len(rest):
            raise SubledgerError(ErrorCode.E_CHECK_FAILED, "The replay evidence is incomplete.")
        ordered = iter(signals)
        tune_evidence = tuple(None if by_lookup else next(ordered) for _, _, by_lookup in dev)
        test_evidence = tuple(
            None if result.answer is None else next(ordered) for result in results
        )
        capture(WindowPredictionEvidence(tune_evidence, test_evidence))
    return results, threshold, extras


def _threshold_text(value: float | None) -> str | None:
    return None if value is None else repr(value)
