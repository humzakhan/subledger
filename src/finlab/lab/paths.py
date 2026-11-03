"""Data roots and the split guard shared by every lab tool.

Real rows are read only by local processes run on the user's machine. Tools
print allowlisted aggregates; never descriptors, IDs or per-row errors.
"""
from __future__ import annotations

import os
from pathlib import Path

DATA_ENV = 'FINLAB_DATA_ROOT'
REAL_ENV = 'FINLAB_REAL_ROOT'
SPLITS = ('work', 'holdout', 'fresh')  # fresh: post-holdout statements, gated like holdout
DEV_SPLIT = 'work'
HOLDOUT_NAMES = frozenset({'review_holdout.csv'})


class HoldoutRefused(PermissionError):
    """Raised when a non-gate tool would touch holdout data."""


def _first_existing(*candidates: Path) -> Path:
    for path in candidates:
        if path.exists():
            return path
    return candidates[0]


def data_root() -> Path:
    """Root of finance-models-data (Windows or WSL mount), overridable by env."""
    if value := os.environ.get(DATA_ENV):
        return Path(value)
    return _first_existing(Path('F:/projects/finance-models-data'),
                           Path('/mnt/f/projects/finance-models-data'))


def real_root() -> Path:
    """Private real-statement root (real-extract layout: ledger/, labels/)."""
    if value := os.environ.get(REAL_ENV):
        return Path(value)
    return data_root() / 'private' / 'real-v1'


def lab_root() -> Path:
    """Local, private lab outputs: registry, runs, ledgers, models."""
    return data_root() / 'private' / 'lab'


def check_split(split: str, *, gate: bool = False) -> str:
    """Allow the dev split freely; holdout and fresh only through the release gate."""
    if split not in SPLITS:
        raise ValueError(f'unknown_split:{split}')
    if split != DEV_SPLIT and not gate:
        raise HoldoutRefused('holdout_requires_release_gate')
    return split


def check_path(path: Path, *, gate: bool = False) -> Path:
    """Refuse holdout files unless called by the release gate."""
    resolved = Path(path).resolve()
    if not gate and (resolved.name in HOLDOUT_NAMES or 'holdout' in resolved.parts or 'fresh' in resolved.parts):
        raise HoldoutRefused('holdout_requires_release_gate')
    return resolved
