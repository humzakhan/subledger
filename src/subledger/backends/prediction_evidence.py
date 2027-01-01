"""Optional prediction-time signals for Classify (SPEC-016 section 1.18)."""

from dataclasses import dataclass

__all__ = ["PredictionEvidence"]


@dataclass(frozen=True, slots=True)
class PredictionEvidence:
    """A missing signal is None. An unsupported route returns no record."""

    head_top_probability: float | None = None
    head_top_gap: float | None = None
    chosen_head_probability: float | None = None
    chosen_log_yes: float | None = None
    head_agrees: bool | None = None
    final_confidence: float | None = None
    final_margin: float | None = None
    nearest_train_similarity: float | None = None
    neighbour_agreement: float | None = None
    train_support: int | None = None
