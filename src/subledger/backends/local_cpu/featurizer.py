"""The hashed count featurizer and the IDF weighting (SPEC-009 1.4). No sklearn."""

import hashlib
import math
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING

from subledger.core import JsonValue, canonical_json

if TYPE_CHECKING:
    import numpy as np
    from numpy.typing import NDArray

__all__ = ["apply_idf", "feature_index", "hashed_vector", "row_text", "tokenize"]

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _field_text(value: JsonValue) -> str:
    if value is None:
        return ""
    return value if isinstance(value, str) else canonical_json(value).decode()


def row_text(row: Mapping[str, JsonValue], text_fields: Sequence[str]) -> str:
    """Join the text fields with one space. A missing or null field is empty."""
    return " ".join(_field_text(row.get(name)) for name in text_fields)


def tokenize(text: str) -> list[str]:
    """Lowercase, then take tokens matching `[a-z0-9]+`."""
    return _TOKEN_RE.findall(text.lower())


def feature_index(gram: str, n_features_log2: int) -> int:
    """Return the blake2b feature index of one n-gram."""
    digest = hashlib.blake2b(gram.encode("utf-8"), digest_size=4).digest()
    return int.from_bytes(digest, "big") % (1 << n_features_log2)


def _normalise(vector: Mapping[int, float]) -> dict[int, float]:
    norm = math.sqrt(math.fsum(value * value for value in vector.values()))
    return {index: vector[index] / norm for index in sorted(vector)} if norm > 0 else {}


def hashed_vector(text: str, *, n_features_log2: int = 16, ngram_max: int = 2) -> dict[int, float]:
    """Return the L2-normalised hashed count vector as `{index: value}`; empty for empty text."""
    tokens = tokenize(text)
    counts = Counter(
        feature_index(" ".join(tokens[start : start + size]), n_features_log2)
        for size in range(1, ngram_max + 1)
        for start in range(len(tokens) - size + 1)
    )
    return _normalise(counts)


def apply_idf(vector: Mapping[int, float], idf: "NDArray[np.float32]") -> dict[int, float]:
    """Multiply by `idf` and L2-normalise again."""
    return _normalise({index: value * float(idf[index]) for index, value in vector.items()})
