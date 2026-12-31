"""Frozen cosine category evidence for a replay prefix (SPEC-016 section 1.11)."""

from collections.abc import Callable, Mapping, Sequence

from subledger.backends.confidence import RankedPrediction
from subledger.backends.torch_common.method import finite_confidence, row_texts
from subledger.backends.torch_common.ml import Dynamic, load_ml
from subledger.core import ErrorCode, JsonValue, SubledgerError

__all__ = ["CategoryEvidence"]

_TEMPERATURE = 0.10
_BATCH = 256  # bound the query-by-history similarity matrix
_SHORTLIST = 5


def _vectors(encode: Callable[[Sequence[str]], Dynamic], texts: Sequence[str]) -> Dynamic:
    np = load_ml("numpy")
    vectors = np.asarray(encode(texts), dtype=np.float64)
    if vectors.ndim != 2 or len(vectors) != len(texts) or not np.isfinite(vectors).all():  # noqa: PLR2004 - matrix
        raise SubledgerError(ErrorCode.E_CHECK_FAILED, "The model gave unusable category vectors.")
    # The encoder gives unit vectors (or zeros). Re-normalise at the calculation precision.
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.where(norms > 0.0, norms, 1.0)


class CategoryEvidence:
    """Immutable evidence inputs and lazily computed vectors for one training prefix."""

    def __init__(
        self,
        categories: tuple[str, ...],
        definitions: Mapping[str, str],
        text_fields: Sequence[str],
        history: Sequence[Mapping[str, JsonValue]],
        truths: Sequence[str],
    ) -> None:
        self._categories = categories
        self._place = {label: i for i, label in enumerate(categories)}
        self._text_fields = tuple(text_fields)
        self._prototypes = [
            f"{label}\n{definitions[label]}" if label in definitions else label
            for label in categories
        ]
        # Deduplicate equal example texts across labels, while keeping each label's membership.
        self._history: list[str] = []
        positions: dict[str, int] = {}
        by_label: dict[int, set[int]] = {}
        for text, label in zip(row_texts(history, text_fields), truths, strict=True):
            if text not in positions:
                positions[text] = len(self._history)
                self._history.append(text)
            by_label.setdefault(self._place[label], set()).add(positions[text])
        self._by_label = {key: sorted(value) for key, value in by_label.items()}
        self._vectors: Dynamic = None

    def rank(
        self,
        inputs: Sequence[Mapping[str, JsonValue]],
        answers: Sequence[RankedPrediction],
        encode: Callable[[Sequence[str]], Dynamic],
    ) -> list[RankedPrediction]:
        if not inputs:
            return []
        np = load_ml("numpy")
        if self._vectors is None:
            self._vectors = _vectors(encode, self._prototypes + self._history)
        prototypes = self._vectors[: len(self._categories)]
        earlier = self._vectors[len(self._categories) :]
        queries = _vectors(encode, row_texts(inputs, self._text_fields))
        found: list[RankedPrediction] = []
        for start in range(0, len(queries), _BATCH):
            chunk = queries[start : start + _BATCH]
            semantic = np.clip(chunk @ prototypes.T, -1.0, 1.0)
            if len(earlier):
                similarity = np.clip(chunk @ earlier.T, -1.0, 1.0)
                for key, columns in self._by_label.items():
                    semantic[:, key] = (semantic[:, key] + similarity[:, columns].max(axis=1)) / 2
            logits = semantic / _TEMPERATURE
            exp = np.exp(logits - logits.max(axis=1, keepdims=True))
            mixed = exp / (2 * exp.sum(axis=1, keepdims=True))
            for line, answer in zip(mixed, answers[start : start + _BATCH], strict=True):
                for label, score in zip(answer.labels, answer.scores, strict=True):
                    line[self._place[label]] += score / 2
                indices: list[int] = np.argsort(-line, kind="stable")[:_SHORTLIST].tolist()
                scores = tuple(finite_confidence(float(line[i])) for i in indices)
                found.append(
                    RankedPrediction(
                        tuple(self._categories[i] for i in indices),
                        scores[0],
                        scores[0] - scores[1],
                        scores,
                    )
                )
        return found
