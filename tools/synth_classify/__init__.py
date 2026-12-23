"""Synthetic data for the Classify recipes: `python -m tools.synth_classify`."""

from tools.synth_classify.generator import (
    DEFAULT_AMBIGUOUS_PCT,
    DEFAULT_ROWS,
    DEFAULT_SEED,
    SyntheticRow,
    generate_rows,
    render_csv,
)
from tools.synth_classify.profiles import DEFAULT_PROFILE, PROFILES, Profile

__all__ = [
    "DEFAULT_AMBIGUOUS_PCT",
    "DEFAULT_PROFILE",
    "DEFAULT_ROWS",
    "DEFAULT_SEED",
    "PROFILES",
    "Profile",
    "SyntheticRow",
    "generate_rows",
    "render_csv",
]
