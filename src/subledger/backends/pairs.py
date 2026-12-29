"""Pair scoring (SPEC-009 1.6): the two labels and the one conversion from output to score."""

from collections.abc import Mapping
from typing import Final

from subledger.core import ErrorCode, JsonValue, SubledgerError

__all__ = ["PAIR_LABELS", "pair_score"]

PAIR_LABELS: Final = ("yes", "no")


def pair_score(output: Mapping[str, JsonValue]) -> float:
    """The score of a pair, the probability of `yes`, from a predictor output.

    `confidence` is that of the returned `label`. No other code converts one into the other.
    """
    label, confidence = output.get("label"), output.get("confidence")
    if label not in PAIR_LABELS or not isinstance(confidence, float) or not 0 <= confidence <= 1:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Not the output of a pair scorer.")
    return confidence if label == "yes" else 1 - confidence
