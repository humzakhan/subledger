"""The decision threshold: the only accept or review code (SPEC-009 1.4). No sklearn."""

from collections.abc import Sequence
from fractions import Fraction
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from subledger.backends.base import DECISION_FILE, verify_manifest
from subledger.core import ErrorCode, SubledgerError, atomic_write_bytes, canonical_json

__all__ = ["Decision", "decide", "load_decision", "select_threshold", "write_decision"]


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
    limit = Fraction(max_accepted_error)
    ordered = sorted(dev, key=lambda pair: -pair[0])
    lowest: float | None = None
    accepted = errors = 0
    # Walk from the highest confidence down. A cut is complete after the last row of a tie group.
    for index, (confidence, correct) in enumerate(ordered):
        accepted += 1
        errors += not correct
        if index + 1 < len(ordered) and ordered[index + 1][0] == confidence:
            continue
        if Fraction(errors, accepted) <= limit:
            lowest = confidence
    return lowest


def decide(confidence: float, threshold: float | None) -> bool:
    """Return True when the row is accepted, False when it goes to review."""
    return threshold is not None and confidence >= threshold


def write_decision(
    max_accepted_error: str, dev: Sequence[tuple[float, bool]], artifact_dir: Path
) -> None:
    """Choose the threshold on `dev` and write `decision.json`."""
    threshold = select_threshold(dev, max_accepted_error)
    accepted = [correct for confidence, correct in dev if decide(confidence, threshold)]
    decision = Decision(
        threshold=threshold,
        max_accepted_error=max_accepted_error,
        n_dev=len(dev),
        dev_accepted=len(accepted),
        dev_errors=accepted.count(False),
    )
    atomic_write_bytes(artifact_dir / DECISION_FILE, canonical_json(decision.model_dump()))


def load_decision(artifact_dir: Path) -> Decision:
    """Verify the manifest, then read `decision.json`. A changed file raises `E_VALIDATION`."""
    manifest = verify_manifest(artifact_dir)
    if DECISION_FILE not in {entry.path for entry in manifest.files}:
        raise SubledgerError(ErrorCode.E_VALIDATION, "artifact_hash_mismatch")
    return Decision.model_validate_json((artifact_dir / DECISION_FILE).read_bytes())
