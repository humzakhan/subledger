"""Deterministic train, dev and holdout assignment (SPEC-006 section 1.4)."""

from collections.abc import Sequence
from typing import Final, Literal

from subledger.storage.bucket import bucket

__all__ = ["EVALUATION_KIND", "Partition", "SplitMethod", "bucket", "partition", "time_cutoffs"]

Partition = Literal["train", "dev", "holdout"]
SplitMethod = Literal["time", "group", "random"]

EVALUATION_KIND: Final[dict[SplitMethod, str]] = {
    "time": "future_transactions",
    "group": "unseen_groups",
    "random": "random_rows",
}


def partition(b: int, *, train: int, dev: int) -> Partition:
    """`b < train` is train, `b < train + dev` is dev, else holdout."""
    raise NotImplementedError


def time_cutoffs(dates_sorted: Sequence[str], *, dev: int, holdout: int) -> tuple[str, str]:
    """Return `(holdout_cut, dev_cut)` from ascending ISO dates."""
    raise NotImplementedError
