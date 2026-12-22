"""The hashed count featurizer and the IDF weighting (SPEC-009 1.4). No sklearn."""

from collections.abc import Mapping, Sequence

import numpy as np
from numpy.typing import NDArray

from subledger.core import JsonValue

__all__ = ["apply_idf", "feature_index", "hashed_vector", "row_text", "tokenize"]


def row_text(row: Mapping[str, JsonValue], text_fields: Sequence[str]) -> str:
    """Join the text fields with one space. A missing or null field is empty."""
    raise NotImplementedError


def tokenize(text: str) -> list[str]:
    """Lowercase, then take tokens matching `[a-z0-9]+`."""
    raise NotImplementedError


def feature_index(gram: str, n_features_log2: int) -> int:
    """Return the blake2b feature index of one n-gram."""
    raise NotImplementedError


def hashed_vector(text: str, *, n_features_log2: int = 16, ngram_max: int = 2) -> dict[int, float]:
    """Return the L2-normalised hashed count vector as `{index: value}`; empty for empty text."""
    raise NotImplementedError


def apply_idf(vector: Mapping[int, float], idf: NDArray[np.float32]) -> dict[int, float]:
    """Multiply by `idf` and L2-normalise again."""
    raise NotImplementedError
