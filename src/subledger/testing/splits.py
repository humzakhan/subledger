"""Shared fixture: a tiny synthetic train and dev Parquet pair (SPEC-006 section 1.7 columns).

All rows are fictional. Every value in `input_json` and `label_json` is made up for tests.
"""

from dataclasses import dataclass
from pathlib import Path

__all__ = ["SplitPair", "write_split_pair"]


@dataclass(frozen=True, slots=True)
class SplitPair:
    train_path: Path
    dev_path: Path
    n_train: int
    n_dev: int


def write_split_pair(out_dir: Path) -> SplitPair:
    """Write `train.parquet` and `dev.parquet` under `out_dir` and describe them."""
    raise NotImplementedError
