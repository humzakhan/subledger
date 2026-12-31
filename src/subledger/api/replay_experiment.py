"""Prediction and threshold fitting for the opt-in replay experiment (SPEC-016 1.11)."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, runtime_checkable

from subledger.api.replay_rerank import RerankPrediction
from subledger.backends.category_evidence import CategoryEvidence
from subledger.backends.confidence import RankedPrediction, load_ranked_predictor
from subledger.backends.lookup_first import (
    LOOKUP_CONFIDENCE,
    PAYEE_LOOKUP,
    lookup_first_dev,
    route_lookup,
)
from subledger.backends.registry import load_predictor
from subledger.backends.rerank import ExampleIndex, RerankExample, RerankFit
from subledger.backends.threshold import load_decision, select_threshold
from subledger.backends.torch_common.ml import Dynamic
from subledger.core import ErrorCode, JsonValue, SubledgerError

__all__ = ["ExperimentWindow"]


@runtime_checkable
class _Encoder(Protocol):
    def encode_texts(self, texts: Sequence[str]) -> Dynamic: ...


@dataclass(frozen=True, slots=True)
class ExperimentWindow:
    artifacts: Path
    model: str
    semantic: CategoryEvidence | None
    lexical: ExampleIndex | None

    def _shortlists(
        self, inputs: Sequence[Mapping[str, JsonValue]]
    ) -> tuple[list[RankedPrediction], list[RankedPrediction]]:
        if not inputs:
            return [], []
        predictor = load_ranked_predictor(self.artifacts / self.model)
        raw = predictor.predict_ranked(inputs)
        if self.semantic is None:
            return raw, raw
        if not isinstance(predictor, _Encoder):
            raise SubledgerError(
                ErrorCode.E_VALIDATION, "Category evidence needs a frozen encoder."
            )
        return raw, self.semantic.rank(inputs, raw, predictor.encode_texts)

    def _route(
        self, inputs: Sequence[Mapping[str, JsonValue]]
    ) -> tuple[list[dict[str, JsonValue]], list[int]]:
        lookup = self.artifacts / PAYEE_LOOKUP
        return route_lookup(inputs, load_predictor(lookup), load_decision(lookup).threshold)

    def examples(
        self, inputs: Sequence[Mapping[str, JsonValue]], truths: Sequence[str]
    ) -> list[RerankExample]:
        if self.lexical is None:
            raise SubledgerError(
                ErrorCode.E_INTERNAL, "Historical reranking needs lexical evidence."
            )
        _, rest = self._route(inputs)
        routed = [inputs[i] for i in rest]
        _, shortlist = self._shortlists(routed)
        return [
            (features, answer.labels.index(truths[i]) if truths[i] in answer.labels else None)
            for i, answer, features in zip(
                rest, shortlist, self.lexical.features(routed, shortlist), strict=True
            )
        ]

    def _changed(
        self, fit: RerankFit, inputs: Sequence[Mapping[str, JsonValue]]
    ) -> list[RerankPrediction]:
        raw, shortlist = self._shortlists(inputs)
        if fit.weights is None or not shortlist:
            chosen = [(answer.labels[0], answer.confidence) for answer in shortlist]
        else:
            if self.lexical is None:
                raise SubledgerError(
                    ErrorCode.E_INTERNAL, "Historical reranking needs lexical evidence."
                )
            chosen = [
                fit.rerank(answer, features)
                for answer, features in zip(
                    shortlist, self.lexical.features(inputs, shortlist), strict=True
                )
            ]
        return [
            RerankPrediction(label, confidence, original)
            for (label, confidence), original in zip(chosen, raw, strict=True)
        ]

    def tune(self, dev_path: Path, limit: str, fit: RerankFit) -> float | None:
        dev = lookup_first_dev(self.artifacts / PAYEE_LOOKUP, self.artifacts / self.model, dev_path)
        if fit.weights is None and self.semantic is None:
            return select_threshold(
                [(p.confidence, p.label == row.label) for row, p, _ in dev], limit
            )
        changed = iter(self._changed(fit, [row.inputs for row, _, lookup in dev if not lookup]))
        outcomes: list[tuple[float, bool]] = []
        for row, ordinary, lookup in dev:
            answer = ordinary if lookup else next(changed)
            outcomes.append((answer.confidence, answer.label == row.label))
        return select_threshold(outcomes, limit)

    def predict(
        self, inputs: Sequence[Mapping[str, JsonValue]], fit: RerankFit
    ) -> list[RerankPrediction]:
        lookup, rest = self._route(inputs)
        found = [RerankPrediction(str(item["label"]), LOOKUP_CONFIDENCE, None) for item in lookup]
        changed = self._changed(fit, [inputs[i] for i in rest])
        for i, answer in zip(rest, changed, strict=True):
            found[i] = answer
        return found
