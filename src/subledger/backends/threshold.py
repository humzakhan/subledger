"""The decision threshold: the only accept or review code (SPEC-009 1.4). No sklearn."""

from collections.abc import Sequence
from fractions import Fraction
from pathlib import Path

from pydantic import BaseModel, ConfigDict

__all__ = ["Decision", "decide", "load_decision", "select_threshold"]


class Decision(BaseModel):
    """The content of `decision.json`."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    threshold: float | None
    max_accepted_error: str
    n_dev: int
    dev_accepted: int
    dev_errors: int


def select_threshold(
    dev: Sequence[tuple[float, bool]], max_accepted_error: str | Fraction
) -> float | None:
    """Return the lowest dev confidence whose accepted rows meet the error limit, else None.

    `dev` holds `(confidence, correct)` pairs. `max_accepted_error` is a decimal string such as
    `"0.1"` (a float is not accepted: it is not exact).
    """
    raise NotImplementedError


def decide(confidence: float, threshold: float | None) -> bool:
    """Return True when the row is accepted, False when it goes to review."""
    raise NotImplementedError


def load_decision(artifact_dir: Path) -> Decision:
    """Verify the manifest, then read `decision.json`. A changed file raises `E_VALIDATION`."""
    raise NotImplementedError
