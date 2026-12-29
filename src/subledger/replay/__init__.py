"""Replay past months: windows, counts and the choice between candidates (SPEC-016)."""

from subledger.replay.choose import CandidateVerdict, Choice, choose
from subledger.replay.errors import ReplayError
from subledger.replay.hashing import settings_hash
from subledger.replay.report import (
    Counts,
    PooledCounts,
    RowRecord,
    WindowCounts,
    count_rows,
    pool_seeds,
    pooled_counts,
)
from subledger.replay.windows import (
    PassedMonth,
    Window,
    WindowPlan,
    WindowSettings,
    build_windows,
)

__all__ = [
    "CandidateVerdict",
    "Choice",
    "Counts",
    "PassedMonth",
    "PooledCounts",
    "ReplayError",
    "RowRecord",
    "Window",
    "WindowCounts",
    "WindowPlan",
    "WindowSettings",
    "build_windows",
    "choose",
    "count_rows",
    "pool_seeds",
    "pooled_counts",
    "settings_hash",
]
