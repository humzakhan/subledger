"""The `neighbours` head of `embedding_head`: a weighted vote of the nearest train rows.

SPEC-017 section 1.5. The vectors are unit vectors, so the dot product is the cosine similarity.
It needs numpy only, and imports it on first use.
"""

import math
from collections import Counter
from collections.abc import Sequence

from subledger.backends.torch_common.method import finite_confidence
from subledger.backends.torch_common.ml import Dynamic, load_ml

__all__ = ["vote"]


def vote(
    vectors: Dynamic,
    labels: Sequence[str],
    row_ids: Sequence[str] | Sequence[int] | range,
    query: Dynamic,
    k: int,
) -> tuple[str, float]:
    """Return `(label, confidence)` for one query vector. `vectors[i]` belongs to `labels[i]`.

    A similarity below 0 counts as 0. The `k` most similar rows vote with their similarity, and
    the confidence is the winner's share of all `k` votes. A tie in similarity goes to the lower
    row ID, a tie between labels to the label that sorts first. When no vote is above 0 the
    answer is the majority label of the train rows with confidence 0.
    """
    np = load_ml("numpy")
    # In row-ID order first: the input order then changes neither a tie nor a rounding.
    table = np.asarray(vectors, dtype=np.float64)
    order: Sequence[int] = range(len(labels))
    if not isinstance(row_ids, range):  # a range is in order: no sort and no copy per query
        order = sorted(order, key=lambda index: row_ids[index])
        table = table[order]
    similarity = table @ np.asarray(query, dtype=np.float64)
    similarity = np.maximum(similarity, 0.0)
    nearest = np.argsort(-similarity, kind="stable")[:k]
    votes: dict[str, list[float]] = {}
    for position in nearest:
        votes.setdefault(labels[order[int(position)]], []).append(float(similarity[position]))
    total = math.fsum(value for values in votes.values() for value in values)
    if total <= 0.0:
        counts = Counter(labels)
        return min(counts, key=lambda label: (-counts[label], label)), 0.0
    sums = {label: math.fsum(values) for label, values in votes.items()}
    winner = min(sums, key=lambda label: (-sums[label], label))
    return winner, finite_confidence(sums[winner] / total)  # NaN is an error, not 1.0
