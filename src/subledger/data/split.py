"""Deterministic train, dev and holdout assignment (SPEC-006 section 1.4)."""

from collections.abc import Sequence
from typing import Final, Literal

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.storage.bucket import bucket
from subledger.taskspec.models import SplitSpec

__all__ = ["EVALUATION_KIND", "Partition", "SplitMethod", "bucket", "partition", "time_cutoffs"]

Partition = Literal["train", "dev", "holdout"]
SplitMethod = Literal["time", "group", "random"]

EVALUATION_KIND: Final[dict[SplitMethod, str]] = {
    "time": "future_transactions",
    "group": "unseen_groups",
    "random": "random_rows",
}


def partition(b: int, split: SplitSpec) -> Partition:
    """`b < train` is train, `b < train + dev` is dev, else holdout."""
    if b < split.train:
        return "train"
    return "dev" if b < split.train + split.dev else "holdout"


def time_cutoffs(dates_sorted: Sequence[str], split: SplitSpec) -> tuple[str, str]:
    """Return `(holdout_cut, dev_cut)`: the dates of the task, else from ascending ISO dates."""
    if split.holdout_from is not None and split.dev_from is not None:
        return split.holdout_from, split.dev_from
    n = len(dates_sorted)
    k_h = max(1, n * split.holdout // 100)
    k_d = max(1, n * split.dev // 100)
    if n - k_h - k_d < 0:
        raise SubledgerError(
            ErrorCode.E_HOLDOUT_TOO_SMALL, "partition_empty: too few rows for a time split."
        )
    return dates_sorted[n - k_h], dates_sorted[n - k_h - k_d]
