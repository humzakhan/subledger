"""Classify metrics, intervals and automation counts (SPEC-007 section 1.2)."""

from pathlib import Path

from subledger.scoring.models import DevMetrics

__all__ = ["dev_metrics", "wilson"]


def wilson(num: int, den: int) -> tuple[float, float]:
    """Return the 95% Wilson interval of `num/den`; (0.0, 1.0) when `den` is 0."""
    raise NotImplementedError


def dev_metrics(rung: str, artifact_dir: Path, dev_path: Path) -> DevMetrics:
    """Score `artifact_dir/dev_predictions.parquet` against `dev.parquet` (never the holdout).

    `label_field`, `labels` come from the manifest and the threshold from `decision.json`.
    """
    raise NotImplementedError
