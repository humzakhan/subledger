"""CPU rerank of a frozen head's top-five categories for monthly replay (SPEC-016 1.9).

Evidence is found by text similarity to earlier labelled rows. No model is loaded and no random
number is used. numpy and scipy are imported on first use.
"""

import importlib
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, Literal

from subledger.backends.confidence import RankedPrediction
from subledger.backends.local_cpu.featurizer import InputSettings, apply_idf, hashed_row
from subledger.backends.torch_common.method import finite_confidence
from subledger.backends.torch_common.ml import Dynamic
from subledger.core import JsonValue

if TYPE_CHECKING:
    import numpy as np
    from numpy.typing import NDArray

__all__ = ["ExampleIndex", "RerankExample", "RerankFit", "fit_rerank"]

type RerankExample = tuple[NDArray[np.float64], int | None]

NEIGHBOURS: Final = 10
_FEATURES_LOG2: Final = 18
_INPUTS: Final = InputSettings(char_ngram_min=3, char_ngram_max=5, keep_accents=1)
_FLOOR: Final = 1e-12  # a zero or underflowed probability has a finite logarithm
_IDENTITY: Final = (1.0, 0.0, 0.0)  # the base order and probabilities
_PENALTY: Final = 1.0  # of the squared distance from the identity
_BATCH: Final = 256
_STEPS: Final = 100
_TOLERANCE: Final = 1e-9


class ExampleIndex:
    """Earlier labelled rows. Give them in row-ID order: it breaks ties between neighbours."""

    def __init__(
        self,
        rows: Sequence[Mapping[str, JsonValue]],
        labels: Sequence[str],
        text_fields: Sequence[str],
    ) -> None:
        numpy = importlib.import_module("numpy")
        self._labels = numpy.array(list(labels), dtype=object)
        self._text_fields = list(text_fields)
        vectors = [self._vector(row) for row in rows]
        counts = numpy.zeros(1 << _FEATURES_LOG2, dtype=numpy.int64)
        for vector in vectors:
            counts[list(vector)] += 1
        # IDF over the earlier rows only: a query never counts itself.
        self._idf = (numpy.log((1 + len(vectors)) / (1 + counts)) + 1).astype(numpy.float32)
        self._matrix = self._sparse([apply_idf(vector, self._idf) for vector in vectors])

    def _vector(self, row: Mapping[str, JsonValue]) -> dict[int, float]:
        return hashed_row(
            row, self._text_fields, n_features_log2=_FEATURES_LOG2, ngram_max=2, inputs=_INPUTS
        )

    @staticmethod
    def _sparse(vectors: Sequence[Mapping[int, float]]) -> Dynamic:
        sparse = importlib.import_module("scipy.sparse")
        indptr = [0]
        indices: list[int] = []
        data: list[float] = []
        for vector in vectors:
            indices.extend(vector)
            data.extend(vector.values())
            indptr.append(len(indices))
        shape = (len(vectors), 1 << _FEATURES_LOG2)
        return sparse.csr_matrix((data, indices, indptr), shape=shape, dtype="float64")

    def features(
        self,
        rows: Sequence[Mapping[str, JsonValue]],
        answers: Sequence[RankedPrediction],
    ) -> "list[NDArray[np.float64]]":
        """`(ln p, nearest, share)` of each shortlisted category of each row."""
        found: list[NDArray[np.float64]] = []
        for start in range(0, len(rows), _BATCH):
            queries = self._sparse(
                [apply_idf(self._vector(row), self._idf) for row in rows[start : start + _BATCH]]
            )
            similarity: NDArray[np.float64] = (queries @ self._matrix.T).toarray()
            for line, answer in zip(similarity, answers[start : start + _BATCH], strict=True):
                found.append(self._evidence(line, answer))
        return found

    def _evidence(
        self, similarity: "NDArray[np.float64]", answer: RankedPrediction
    ) -> "NDArray[np.float64]":
        numpy = importlib.import_module("numpy")
        nearest = numpy.argsort(-similarity, kind="stable")[:NEIGHBOURS]
        total = float(similarity[nearest].sum())
        lines: list[tuple[float, float, float]] = []
        for label, probability in zip(answer.labels, answer.scores, strict=True):
            same = similarity[self._labels == label]
            held = float(similarity[nearest][self._labels[nearest] == label].sum())
            lines.append(
                (
                    math.log(max(probability, _FLOOR)),
                    float(same.max()) if same.size else 0.0,
                    held / total if total > 0.0 else 0.0,
                )
            )
        return numpy.array(lines, dtype=numpy.float64)


def _softmax(scores: "NDArray[np.float64]") -> "NDArray[np.float64]":
    numpy = importlib.import_module("numpy")
    exp = numpy.exp(scores - scores.max())
    return exp / exp.sum()


@dataclass(frozen=True, slots=True)
class RerankFit:
    weights: tuple[float, ...] | None  # none keeps the base answers
    status: Literal[
        "fitted", "insufficient_history", "insufficient_examples", "one_outcome", "not_requested"
    ]
    top1_right: int = 0
    top1_wrong: int = 0  # the label is lower in the shortlist
    outside: int = 0  # the label is not in the shortlist, so the row teaches no order

    def rerank(
        self, answer: RankedPrediction, features: "NDArray[np.float64]"
    ) -> tuple[str, float]:
        """Return `(label, confidence)`. A tie keeps the base order."""
        if self.weights is None:
            return answer.labels[0], answer.confidence
        numpy = importlib.import_module("numpy")
        scores = features @ numpy.array(self.weights)
        best = int(numpy.argmax(scores))  # the first of equal scores
        mass = finite_confidence(math.fsum(answer.scores))  # clamped before it is shared out
        return answer.labels[best], finite_confidence(mass * float(_softmax(scores)[best]))


def _loss(
    weights: "NDArray[np.float64]", examples: "Sequence[tuple[NDArray[np.float64], int]]"
) -> "tuple[float, NDArray[np.float64], NDArray[np.float64]]":
    """The penalised negative log likelihood, its gradient and its Hessian."""
    numpy = importlib.import_module("numpy")
    away = weights - numpy.array(_IDENTITY)
    value = _PENALTY * float(away @ away) / 2
    gradient = _PENALTY * away
    hessian = _PENALTY * numpy.eye(len(_IDENTITY))
    for features, truth in examples:
        scores = features @ weights
        chances = _softmax(scores)
        mean = chances @ features
        top = float(scores.max())
        value += top + math.log(float(numpy.exp(scores - top).sum())) - float(scores[truth])
        gradient = gradient + mean - features[truth]
        centred = features - mean
        hessian = hessian + (centred * chances[:, None]).T @ centred
    return value, gradient, hessian


def fit_rerank(examples: Sequence[RerankExample]) -> RerankFit:
    """Fit the conditional logit. An example is its features and the place of the true label."""
    usable = [(features, truth) for features, truth in examples if truth is not None]
    right = sum(truth == 0 for _, truth in usable)
    wrong = len(usable) - right
    outside = len(examples) - len(usable)
    if len(usable) < 2:  # noqa: PLR2004 - two different outcomes are required
        return RerankFit(None, "insufficient_examples", right, wrong, outside)
    if not right or not wrong:
        return RerankFit(None, "one_outcome", right, wrong, outside)
    numpy = importlib.import_module("numpy")
    weights = numpy.array(_IDENTITY)
    value, gradient, hessian = _loss(weights, usable)
    for _ in range(_STEPS):  # damped Newton: the problem is strictly convex
        if float(numpy.abs(gradient).max()) < _TOLERANCE:
            break
        move = numpy.linalg.solve(hessian, gradient)
        size = 1.0
        while size > _TOLERANCE:
            trial = weights - size * move
            found = _loss(trial, usable)
            if found[0] < value:
                break
            size /= 2
        else:
            break  # no smaller loss at the precision of float64
        weights = trial
        value, gradient, hessian = found
    return RerankFit(tuple(float(item) for item in weights), "fitted", right, wrong, outside)
