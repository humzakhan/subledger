"""Frozen local embedding of one replay window, with a synthetic model and no torch."""

from collections.abc import Sequence
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from subledger.core import ErrorCode, SubledgerError, sha256_file
from subledger.replay import diagnostic_embeddings
from subledger.replay.diagnostic_embeddings import EmbeddingCache, build_neighbours
from subledger.replay.diagnostic_types import DiagnosticInputs, EvaluationRow, HistoryRow

_VECTORS = {
    "private east": (1.0, 0.0),
    "private north": (0.0, 1.0),
    "private north-east": (0.6, 0.8),
}


def test_req_016_35_frozen_embeddings_use_local_window_inputs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Neighbour and context diagnostics MUST use only earlier window train rows, with optional
    frozen local inference and pooled, suppressed counts."""
    weights = tmp_path / "weights"
    weights.mkdir()
    (weights / "config.json").write_text("synthetic", encoding="utf-8")
    entry = SimpleNamespace(file_sha256={"config.json": sha256_file(weights / "config.json")})
    registry = SimpleNamespace(resolve_for_job=lambda model_id: entry)
    loaded: list[tuple[Path, str]] = []
    embedded: list[tuple[list[str], int, int]] = []

    class _Encoder:
        def __init__(self, directory: Path, device: str) -> None:
            loaded.append((directory, device))

        def embed(self, texts: Sequence[str], *, max_length: int, batch_size: int) -> object:
            embedded.append((list(texts), max_length, batch_size))
            return np.array([_VECTORS[text] for text in texts], dtype=np.float32)

    monkeypatch.setattr(diagnostic_embeddings, "load_registry", lambda: registry)
    monkeypatch.setattr(diagnostic_embeddings, "Encoder", _Encoder)
    monkeypatch.setattr(diagnostic_embeddings, "make_deterministic", lambda device: None)
    history = (
        HistoryRow("h-b", "private east", 0),
        HistoryRow("h-c", "private north", 1),
        HistoryRow("h-a", "private east", 1),  # the same text: the lower row ID goes first
    )
    first = DiagnosticInputs(history, (EvaluationRow("q1", "private east", 0, 0, 0, True),))
    cache = EmbeddingCache()

    found = build_neighbours(first, weights, top_k=5, max_length=64, batch_size=4, cache=cache)

    assert loaded == [(weights, "cpu")]
    assert [sorted(texts) for texts, _, _ in embedded] == [["private east", "private north"]]
    assert embedded[0][1:] == (64, 4)
    assert [item.row_id for item in found["q1"]] == ["h-a", "h-b", "h-c"]
    assert [item.score for item in found["q1"]] == [1.0, 1.0, 0.0]

    later = DiagnosticInputs(history, (EvaluationRow("q2", "private north-east", 1, 1, 1, True),))
    found = build_neighbours(later, weights, top_k=1, max_length=64, batch_size=4, cache=cache)

    assert [item.row_id for item in found["q2"]] == ["h-c"]
    assert found["q2"][0].score == pytest.approx(0.8)
    assert len(loaded) == 1  # one load for all windows
    assert embedded[-1][0] == ["private north-east"]  # earlier texts come from memory

    (weights / "config.json").write_text("changed", encoding="utf-8")
    with pytest.raises(SubledgerError) as caught:
        build_neighbours(first, weights, cache=EmbeddingCache())
    assert caught.value.code is ErrorCode.E_CHECK_FAILED
    assert "private" not in str(caught.value)
    assert len(loaded) == 1
