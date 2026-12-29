"""The hashed count featurizer and the IDF weighting (SPEC-009 1.4). No sklearn."""

import hashlib
import math
import re
import unicodedata
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import TYPE_CHECKING, Final

from subledger.core import JsonValue, canonical_json

if TYPE_CHECKING:
    import numpy as np
    from numpy.typing import NDArray

__all__ = [
    "InputSettings",
    "apply_idf",
    "feature_index",
    "hashed_row",
    "hashed_vector",
    "row_text",
    "row_tokens",
    "tokenize",
]

_TOKEN_RE = re.compile(r"[a-z0-9]+")
# A run of letters or digits of any script: `\w` without the underscore.
_ANY_SCRIPT_RE = re.compile(r"[^\W_]+")
_ISO_DATE_RE: Final = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


@dataclass(frozen=True, slots=True)
class InputSettings:
    """The input clues of SPEC-017 section 1.1. Every default means "off"."""

    char_ngram_min: int = 0  # 0 turns the character pieces off
    char_ngram_max: int = 0
    keep_accents: int = 0
    money_field: str | None = None
    date_field: str | None = None


def _field_text(value: JsonValue) -> str:
    if value is None:
        return ""
    return value if isinstance(value, str) else canonical_json(value).decode()


def row_text(row: Mapping[str, JsonValue], text_fields: Sequence[str]) -> str:
    """Join the text fields with one space. A missing or null field is empty."""
    return " ".join(_field_text(row.get(name)) for name in text_fields)


def tokenize(text: str, *, keep_accents: bool = False) -> list[str]:
    """Lowercase, then take tokens matching `[a-z0-9]+`.

    With `keep_accents` the text is put in NFC first and a token is a run of letters or digits of
    any script.
    """
    if keep_accents:
        return _ANY_SCRIPT_RE.findall(unicodedata.normalize("NFC", text).lower())
    return _TOKEN_RE.findall(text.lower())


def _char_pieces(token: str, low: int, high: int) -> list[str]:
    padded = f" {token} "
    return [
        "#c:" + padded[start : start + size]
        for size in range(low, high + 1)
        for start in range(len(padded) - size + 1)
    ]


def _money_marks(value: JsonValue) -> list[str]:
    amount = value.get("amount_minor") if isinstance(value, dict) else None
    if not isinstance(amount, int) or isinstance(amount, bool):
        return []
    direction = "out" if amount < 0 else "in" if amount > 0 else "zero"
    return [f"#dir:{direction}", f"#dig:{len(str(abs(amount)))}"]


def _date_marks(value: JsonValue) -> list[str]:
    if not isinstance(value, str) or not _ISO_DATE_RE.fullmatch(value):
        return []
    try:
        return [f"#dow:{date.fromisoformat(value).weekday()}"]
    except ValueError:  # not a day of the calendar
        return []


def row_tokens(
    row: Mapping[str, JsonValue], text_fields: Sequence[str], inputs: InputSettings
) -> tuple[list[str], list[str]]:
    """Return the word tokens, which form n-grams, and the single tokens added to them.

    The added tokens hold a `#`, which no word token can, so text cannot imitate them.
    """
    words = tokenize(row_text(row, text_fields), keep_accents=bool(inputs.keep_accents))
    added: list[str] = []
    if inputs.char_ngram_min:
        for word in words:
            added.extend(_char_pieces(word, inputs.char_ngram_min, inputs.char_ngram_max))
    if inputs.money_field:
        added.extend(_money_marks(row.get(inputs.money_field)))
    if inputs.date_field:
        added.extend(_date_marks(row.get(inputs.date_field)))
    return words, added


def feature_index(gram: str, n_features_log2: int) -> int:
    """Return the blake2b feature index of one n-gram."""
    digest = hashlib.blake2b(gram.encode("utf-8"), digest_size=4).digest()
    return int.from_bytes(digest, "big") % (1 << n_features_log2)


def _normalise(vector: Mapping[int, float]) -> dict[int, float]:
    norm = math.sqrt(math.fsum(value * value for value in vector.values()))
    return {index: vector[index] / norm for index in sorted(vector)} if norm > 0 else {}


def _count(
    words: Sequence[str], added: Sequence[str], n_features_log2: int, ngram_max: int
) -> dict[int, float]:
    counts = Counter(
        feature_index(" ".join(words[start : start + size]), n_features_log2)
        for size in range(1, ngram_max + 1)
        for start in range(len(words) - size + 1)
    )
    counts.update(feature_index(token, n_features_log2) for token in added)
    return _normalise(counts)


def hashed_vector(text: str, *, n_features_log2: int = 16, ngram_max: int = 2) -> dict[int, float]:
    """Return the L2-normalised hashed count vector as `{index: value}`; empty for empty text."""
    return _count(tokenize(text), [], n_features_log2, ngram_max)


def hashed_row(
    row: Mapping[str, JsonValue],
    text_fields: Sequence[str],
    *,
    n_features_log2: int,
    ngram_max: int,
    inputs: InputSettings,
) -> dict[int, float]:
    """`hashed_vector` of one row, with the input clues of `inputs`."""
    words, added = row_tokens(row, text_fields, inputs)
    return _count(words, added, n_features_log2, ngram_max)


def apply_idf(vector: Mapping[int, float], idf: "NDArray[np.float32]") -> dict[int, float]:
    """Multiply by `idf` and L2-normalise again."""
    return _normalise({index: value * float(idf[index]) for index, value in vector.items()})
