"""Synthetic data for the Match task: `python -m tools.synth_match`."""

from tools.synth_match.generator import (
    DEFAULT_CASES,
    DEFAULT_SEED,
    SyntheticRecord,
    generate_records,
    render_csv,
)

__all__ = [
    "DEFAULT_CASES",
    "DEFAULT_SEED",
    "SyntheticRecord",
    "generate_records",
    "render_csv",
]
