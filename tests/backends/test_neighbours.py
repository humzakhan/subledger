"""The `neighbours` head of `embedding_head` on SYNTHETIC unit vectors. No torch."""

import random
from collections.abc import Sequence

import numpy as np
import pytest

from subledger.backends.torch_common.neighbours import vote
from subledger.core import ErrorCode, SubledgerError

type _Row = tuple[str, tuple[float, float], str]  # row_id, vector, label

_ROWS: tuple[_Row, ...] = (
    ("row_1", (1.0, 0.0), "travel"),
    ("row_2", (0.8, 0.6), "meals"),
    ("row_3", (0.6, 0.8), "meals"),
    ("row_4", (0.0, 1.0), "software"),
    ("row_5", (-1.0, 0.0), "travel"),
    ("row_6", (-0.6, 0.8), "travel"),
)


def _vote(rows: Sequence[_Row], query: tuple[float, float], k: int) -> tuple[str, float]:
    return vote(
        np.array([vector for _, vector, _ in rows], dtype=np.float32),
        [label for _, _, label in rows],
        [row_id for row_id, _, _ in rows],
        np.array(query, dtype=np.float32),
        k,
    )


def test_req_017_30_vote_and_order() -> None:
    """REQ-017-30: a similarity-weighted vote of the k nearest; row order changes nothing; no
    positive vote gives the majority label at 0."""
    # Nearest three of (1, 0): travel 1.0, meals 0.8, meals 0.6.
    label, confidence = _vote(_ROWS, (1.0, 0.0), 3)
    assert (label, confidence) == ("meals", pytest.approx(1.4 / 2.4))

    # A tie between labels goes to the one that sorts first.
    assert _vote(_ROWS[:2], (0.9486833, 0.3162278), 2)[0] == "meals"
    tied = (("row_a", (0.8, 0.6), "travel"), ("row_b", (0.8, -0.6), "meals"))
    assert _vote(tied, (1.0, 0.0), 2) == ("meals", 0.5)
    # A tie in similarity at the k-th place goes to the lower row ID.
    assert _vote(tied, (1.0, 0.0), 1) == ("travel", 1.0)
    assert _vote(tied[::-1], (1.0, 0.0), 1) == ("travel", 1.0)

    shuffled = list(_ROWS)
    for seed in range(5):
        random.Random(seed).shuffle(shuffled)  # noqa: S311 - seeded test shuffle, not security
        for k in (1, 3, 5, 50):
            assert _vote(shuffled, (1.0, 0.0), k) == _vote(_ROWS, (1.0, 0.0), k)

    # No similarity above 0: the majority label of all train rows.
    assert _vote(_ROWS, (0.0, -1.0), 3) == ("travel", 0.0)


def test_req_009_28_neighbour_vote_must_be_finite() -> None:
    """REQ-009-28: a vector that is not finite is a failed check, never a certain answer."""
    with pytest.raises(SubledgerError) as refused:
        _vote(_ROWS, (float("nan"), 0.0), 3)
    assert refused.value.code is ErrorCode.E_CHECK_FAILED
