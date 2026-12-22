"""The protected store: the only module that opens paths under the protected home (REQ-001-28)."""

import sqlite3
from collections.abc import Sequence
from pathlib import Path
from typing import Final

from subledger.core.types import JsonValue
from subledger.storage.binding import StoreBinding
from subledger.storage.records import (
    CarveRecord,
    FrozenControls,
    HoldoutRow,
    HoldoutState,
    ProtectedControls,
)

__all__ = [
    "PROTECTED_DDL",
    "CarveRecord",
    "FrozenControls",
    "HoldoutRow",
    "HoldoutState",
    "ProtectedControls",
    "ProtectedStore",
]

PROTECTED_DDL: Final = """
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE controls(
  key TEXT PRIMARY KEY, value INTEGER NOT NULL CHECK (typeof(value) = 'integer'));
CREATE TABLE frozen(
  task TEXT PRIMARY KEY, gate_json TEXT NOT NULL, metric_json TEXT NOT NULL,
  split_json TEXT NOT NULL, spec_hash TEXT NOT NULL, scorer_hash TEXT NOT NULL,
  privacy_class TEXT NOT NULL, project_id TEXT NOT NULL, dataset_id TEXT NOT NULL,
  locked_at TEXT NOT NULL);
CREATE TABLE carves(
  task TEXT PRIMARY KEY, state TEXT NOT NULL CHECK (state IN ('pending','complete')),
  source_name TEXT NOT NULL, source_sha256 TEXT NOT NULL, ds_id TEXT NOT NULL,
  started_at TEXT NOT NULL);
CREATE TABLE holdout_evals(
  seq INTEGER PRIMARY KEY AUTOINCREMENT, task TEXT NOT NULL, run_id TEXT NOT NULL,
  ts TEXT NOT NULL, spec_hash TEXT NOT NULL, holdout_hash TEXT NOT NULL,
  scorer_hash TEXT NOT NULL, report_id TEXT NOT NULL);
CREATE TABLE champions(
  seq INTEGER PRIMARY KEY AUTOINCREMENT, task TEXT NOT NULL, run_id TEXT NOT NULL,
  report_id TEXT NOT NULL, spec_hash TEXT NOT NULL, promoted_at TEXT NOT NULL);
"""


class ProtectedStore:
    """`<protected_home>/<project_id>/`, mode 0700, files 0600."""

    def __init__(self, root: Path) -> None:
        """Wrap an existing store directory. Use `create` or `open`."""
        self.root = root

    @classmethod
    def create(
        cls,
        protected_home: Path,
        project_id: str,
        controls: ProtectedControls,
        *,
        project_root: Path,
    ) -> "ProtectedStore":
        """Create the store and its schema. `project init` only."""
        raise NotImplementedError

    @classmethod
    def open(cls, binding: StoreBinding) -> "ProtectedStore":
        """Open an existing store. It never creates. `E_VALIDATION` on any missing or wrong part."""
        raise NotImplementedError

    def connect(self) -> sqlite3.Connection:
        """Return a new connection to `protected.sqlite`. The caller closes it."""
        raise NotImplementedError

    def holdout_state(self, task: str) -> HoldoutState:
        raise NotImplementedError

    def check_binding(
        self, task: str, *, privacy_class: str, dataset_id: str | None = None
    ) -> None:
        """Call before `run start`, `eval run` and `predict run` read or print anything.

        `E_HOLDOUT_NOT_LOCKED` with no completed carve, `E_PRIVACY_REFUSED` when the privacy
        class differs from the frozen one, `E_VALIDATION` when the task, project or dataset does.
        """
        raise NotImplementedError

    def controls(self) -> ProtectedControls:
        raise NotImplementedError

    def bucket(self, key: str) -> int:
        """Return `bucket(salt, key)`. The salt itself is never returned."""
        raise NotImplementedError

    def freeze(self, task: str, frozen: FrozenControls) -> None:
        """Write the `frozen` row (the lock) and complete a pending carve. Once per task."""
        raise NotImplementedError

    def holdout_label_counts(self, task: str, label_field: str) -> dict[str, int]:
        raise NotImplementedError

    def holdout_append(self, task: str, rows: Sequence[HoldoutRow]) -> None:
        """Append rows. `E_HOLDOUT_LOCKED` once the task is locked."""
        raise NotImplementedError

    def holdout_lock(self, task: str, frozen: FrozenControls) -> HoldoutState:
        raise NotImplementedError

    def holdout_read(self, task: str) -> list[HoldoutRow]:
        """Return the holdout rows. ONLY `subledger.scoring` may call this (SPEC-007)."""
        raise NotImplementedError

    def holdout_write_predictions(
        self, task: str, run_id: str, rows: Sequence[dict[str, JsonValue]]
    ) -> None:
        """Write `holdout/<task>/predictions/<run_id>.jsonl`."""
        raise NotImplementedError

    def write_outputs(self, task: str, ref: str, rows: Sequence[dict[str, JsonValue]]) -> None:
        """Write `outputs/<task>/<ref>.jsonl`: raw `predict run` items (REQ-013-35)."""
        raise NotImplementedError

    # Carve staging (SPEC-006 section 1.6). Only `subledger.data.holdout` calls these.

    def carve_record(self, task: str) -> CarveRecord | None:
        raise NotImplementedError

    def carve_context(self, task: str) -> dict[str, JsonValue]:
        """Return what `begin_carve` stored for a resume."""
        raise NotImplementedError

    def begin_carve(
        self,
        task: str,
        *,
        source_name: str,
        source_sha256: str,
        ds_id: str,
        context: dict[str, JsonValue],
    ) -> None:
        """Insert the `carves` row `pending`."""
        raise NotImplementedError

    def stage_holdout(self, task: str, rows: Sequence[HoldoutRow]) -> None:
        raise NotImplementedError

    def has_holdout_rows(self, task: str) -> bool:
        """True when holdout rows are staged or already in place."""
        raise NotImplementedError

    def seal_source(self, task: str, source: Path, sha256: str) -> None:
        """Copy `source` into `sealed/<task>/` and verify the digest before the final name."""
        raise NotImplementedError

    def sealed_source(self, task: str) -> Path | None:
        """Return the sealed copy, or None when there is none. It does not check the digest."""
        raise NotImplementedError

    def promote_holdout(self, task: str) -> None:
        """Move staged rows to `holdout/<task>/rows.jsonl` and remove the staging directory."""
        raise NotImplementedError
