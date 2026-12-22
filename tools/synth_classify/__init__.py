"""Synthetic data for the Classify example task: `python -m tools.synth_classify`."""

from tools.synth_classify.generator import (
    DEFAULT_AMBIGUOUS_PCT,
    DEFAULT_ROWS,
    DEFAULT_SEED,
    HEADER,
    LABELS,
    SyntheticRow,
    generate_rows,
    render_csv,
)

__all__ = [
    "DEFAULT_AMBIGUOUS_PCT",
    "DEFAULT_ROWS",
    "DEFAULT_SEED",
    "HEADER",
    "LABELS",
    "SyntheticRow",
    "generate_rows",
    "render_csv",
]
