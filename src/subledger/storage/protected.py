"""The protected store: the only module that opens paths under the protected home (REQ-001-28)."""

import json
import os
import secrets
import shutil
import sqlite3
from collections import Counter
from collections.abc import Generator, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

from pydantic import TypeAdapter

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.fsio import atomic_write_bytes
from subledger.core.ids import canonical_json, content_id, random_id, sha256_bytes, sha256_file
from subledger.core.types import JsonValue, utc_now_iso
from subledger.storage.binding import StoreBinding
from subledger.storage.bucket import bucket
from subledger.storage.fsperm import private_mkdir, safe_segment
from subledger.storage.records import (
    CarveRecord,
    ChampionRecord,
    Evidence,
    FrozenControls,
    HoldoutRow,
    HoldoutState,
    ProtectedControls,
    Receipt,
    SplitKeys,
)

__all__ = [
    "PROTECTED_DDL",
    "CarveRecord",
    "ChampionRecord",
    "FrozenControls",
    "HoldoutRow",
    "HoldoutState",
    "ProtectedControls",
    "ProtectedStore",
    "Receipt",
    "SplitKeys",
]

# Added in M1 (SPEC-007 section 1.6). `open` adds them to an older store (REQ-001-43).
_M1_DDL: Final = """
CREATE TABLE IF NOT EXISTS approvals(
  seq INTEGER PRIMARY KEY AUTOINCREMENT, record_sha256 TEXT NOT NULL,
  task TEXT NOT NULL, run_id TEXT NOT NULL, report_id TEXT NOT NULL, confirmed_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS receipts(
  report_id TEXT NOT NULL, task TEXT NOT NULL, run_id TEXT NOT NULL,
  project_id TEXT NOT NULL, holdout_hash TEXT NOT NULL, scorer_hash TEXT NOT NULL,
  report_sha256 TEXT NOT NULL, artifact_sha256 TEXT NOT NULL, threshold TEXT,
  created_at TEXT NOT NULL, PRIMARY KEY(report_id, run_id));
"""

_M0_DDL: Final = """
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

PROTECTED_DDL: Final = _M0_DDL + _M1_DDL

_DB_NAME: Final = "protected.sqlite"
_M0_TABLES: Final = frozenset(
    {"meta", "controls", "frozen", "carves", "holdout_evals", "champions"}
)
_M1_TABLES: Final = frozenset({"approvals", "receipts"})
_AGENT_USER_KEY: Final = "agent_user"


def _now() -> str:
    return utc_now_iso(lambda: datetime.now(UTC))


def _invalid(message: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, message)


def _locked_error() -> SubledgerError:
    return SubledgerError(ErrorCode.E_HOLDOUT_LOCKED, "The holdout of this task is locked.")


def _connect(db: Path, mode: str) -> sqlite3.Connection:
    """Connect without ever creating the file."""
    return sqlite3.connect(f"{db.as_uri()}?mode={mode}", uri=True)


def _create_tables(con: sqlite3.Connection, ddl: str) -> None:
    for statement in ddl.split(";"):
        if statement.strip():
            con.execute(statement)


def _write_jsonl(path: Path, rows: Sequence[dict[str, JsonValue]]) -> None:
    private_mkdir(path.parent)
    atomic_write_bytes(path, b"".join(canonical_json(row) + b"\n" for row in rows), mode=0o600)


_PREDICTION: Final = TypeAdapter(dict[str, JsonValue])


def _read_rows(path: Path) -> list[HoldoutRow]:
    if not path.is_file():
        return []
    lines = path.read_bytes().split(b"\n")
    return [HoldoutRow.model_validate_json(line) for line in lines if line]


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
        root = protected_home.resolve() / safe_segment(project_id)
        private_mkdir(root.parent)
        root.mkdir(mode=0o700)
        root.chmod(0o700)
        db = root / _DB_NAME
        os.close(os.open(db, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
        db.chmod(0o600)
        meta = {
            "schema_version": "1",
            "project_id": project_id,
            "protected_path": str(root),
            "root": str(project_root.resolve()),
            "salt": secrets.token_hex(16),
        }
        store = cls(root)
        with store._transaction() as con:
            _create_tables(con, PROTECTED_DDL)
            con.executemany("INSERT INTO meta VALUES (?, ?)", sorted(meta.items()))
            con.executemany(
                "INSERT INTO controls VALUES (?, ?)", sorted(controls.model_dump().items())
            )
        return store

    @classmethod
    def open(cls, binding: StoreBinding) -> "ProtectedStore":
        """Open an existing store. `E_VALIDATION` on any missing or wrong part.

        It never creates a store. It adds the tables that a later version introduced, and changes
        no existing row (REQ-001-43).
        """
        root = Path(binding.protected_path)
        db = root / _DB_NAME
        if not db.is_file():
            raise _invalid("The protected store of this project is missing.")
        try:
            con = _connect(db, "ro")
            try:
                tables = {
                    name
                    for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'")
                }
                if not tables >= _M0_TABLES:
                    raise _invalid("The protected store schema is incomplete.")
                meta = dict(con.execute("SELECT key, value FROM meta").fetchall())
            finally:
                con.close()
        except sqlite3.DatabaseError as err:
            raise _invalid("The protected store cannot be read.") from err
        expected = {
            "schema_version": "1",
            "project_id": binding.project_id,
            "protected_path": binding.protected_path,
            "root": binding.root,
        }
        if any(meta.get(key) != value for key, value in expected.items()) or "salt" not in meta:
            raise _invalid("The protected store does not belong to this project.")
        store = cls(root)
        if not tables >= _M1_TABLES:
            with store._transaction() as con:
                _create_tables(con, _M1_DDL)
        return store

    def connect(self) -> sqlite3.Connection:
        """Return a new connection to `protected.sqlite`. The caller closes it."""
        return _connect(self.root / _DB_NAME, "rw")

    @contextmanager
    def _transaction(self) -> Generator[sqlite3.Connection]:
        con = self.connect()
        try:
            with con:
                yield con
        finally:
            con.close()

    def _meta(self, key: str) -> str | None:
        with self._transaction() as con:
            row = con.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return None if row is None else str(row[0])

    def _task_dir(self, area: str, task: str) -> Path:
        return self.root / area / safe_segment(task)

    def _holdout_file(self, task: str) -> Path:
        return self._task_dir("holdout", task) / "rows.jsonl"

    def _staged_file(self, task: str) -> Path:
        return self._task_dir("staging", task) / "rows.jsonl"

    def _frozen(self, task: str) -> tuple[FrozenControls, str] | None:
        with self._transaction() as con:
            row = con.execute(
                "SELECT gate_json, metric_json, split_json, spec_hash, scorer_hash, "
                "privacy_class, project_id, dataset_id, locked_at FROM frozen WHERE task = ?",
                (task,),
            ).fetchone()
        if row is None:
            return None
        gate, metric, split, spec_hash, scorer_hash, privacy, project_id, ds_id, locked_at = row
        frozen = FrozenControls(
            gate=json.loads(gate),
            metric=json.loads(metric),
            split=json.loads(split),
            spec_hash=spec_hash,
            scorer_hash=scorer_hash,
            project_id=project_id,
            task=task,
            privacy_class=privacy,
            dataset_id=ds_id,
        )
        return frozen, str(locked_at)

    def holdout_state(self, task: str) -> HoldoutState:
        rows = _read_rows(self._holdout_file(task))
        locked = self._frozen(task)
        record = self.carve_record(task)
        evidence: Evidence = "empty"
        if rows:
            evidence = "smoke" if any(row.provenance == "synthetic" for row in rows) else "real"
        return HoldoutState(
            task=task,
            locked=locked is not None,
            n_rows=len(rows),
            holdout_hash=content_id("hh", [*sorted(row.row_id for row in rows)]) if rows else None,
            evidence=evidence,
            locked_at=None if locked is None else locked[1],
            frozen=None if locked is None else locked[0],
            carve_state="none" if record is None else record.state,
        )

    def check_binding(
        self, task: str, *, privacy_class: str, dataset_id: str | None = None
    ) -> None:
        """Call before `run start`, `eval run` and `predict run` read or print anything.

        `E_HOLDOUT_NOT_LOCKED` with no completed carve, `E_PRIVACY_REFUSED` when the privacy
        class differs from the frozen one, `E_VALIDATION` when the task, project or dataset does.
        """
        locked = self._frozen(task)
        record = self.carve_record(task)
        if locked is None or (record is not None and record.state != "complete"):
            raise SubledgerError(
                ErrorCode.E_HOLDOUT_NOT_LOCKED, "The holdout of this task is not locked."
            )
        frozen = locked[0]
        if privacy_class != frozen.privacy_class:
            raise SubledgerError(
                ErrorCode.E_PRIVACY_REFUSED,
                "The privacy class differs from the one frozen at the carve.",
                "Restore the privacy class in task.yaml.",
            )
        if frozen.project_id != self._meta("project_id"):
            raise _invalid("The project differs from the one bound at the carve.")
        if dataset_id is not None and dataset_id != frozen.dataset_id:
            raise _invalid("The dataset differs from the one bound at the carve.")

    def controls(self) -> ProtectedControls:
        with self._transaction() as con:
            rows = con.execute("SELECT key, value FROM controls").fetchall()
        return ProtectedControls.model_validate(dict(rows))

    def bucket(self, key: str) -> int:
        """Return `bucket(salt, key)`. The salt itself is never returned."""
        salt = self._meta("salt")
        if salt is None:
            raise _invalid("The protected store has no salt.")
        return bucket(salt, key)

    def freeze(self, task: str, frozen: FrozenControls) -> None:
        """Write the `frozen` row (the lock) and complete a pending carve. Once per task."""
        if frozen.task != task or frozen.project_id != self._meta("project_id"):
            raise _invalid("The frozen controls name another task or project.")
        values = (
            task,
            canonical_json(frozen.gate).decode(),
            canonical_json(frozen.metric).decode(),
            canonical_json(frozen.split).decode(),
            frozen.spec_hash,
            frozen.scorer_hash,
            frozen.privacy_class,
            frozen.project_id,
            frozen.dataset_id,
            _now(),
        )
        try:
            with self._transaction() as con:
                con.execute("INSERT INTO frozen VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", values)
                con.execute("UPDATE carves SET state = 'complete' WHERE task = ?", (task,))
        except sqlite3.IntegrityError as err:
            raise _locked_error() from err

    def holdout_label_counts(self, task: str, label_field: str) -> dict[str, int]:
        rows = _read_rows(self._holdout_file(task))
        return dict(sorted(Counter(str(row.label.get(label_field)) for row in rows).items()))

    def holdout_append(self, task: str, rows: Sequence[HoldoutRow]) -> None:
        """Append rows. `E_HOLDOUT_LOCKED` once the task is locked."""
        if self._frozen(task) is not None:
            raise _locked_error()
        path = self._holdout_file(task)
        everything = [*_read_rows(path), *rows]
        _write_jsonl(path, [row.model_dump(mode="json") for row in everything])

    def holdout_lock(self, task: str, frozen: FrozenControls) -> HoldoutState:
        self.freeze(task, frozen)
        return self.holdout_state(task)

    def holdout_read(self, task: str) -> list[HoldoutRow]:
        """Return the holdout rows. ONLY `subledger.scoring` may call this (SPEC-007)."""
        return _read_rows(self._holdout_file(task))

    def holdout_write_predictions(
        self, task: str, run_id: str, rows: Sequence[dict[str, JsonValue]]
    ) -> None:
        """Write `holdout/<task>/predictions/<run_id>.jsonl`."""
        directory = self._task_dir("holdout", task) / "predictions"
        _write_jsonl(directory / f"{safe_segment(run_id)}.jsonl", rows)

    def holdout_read_predictions(self, task: str, run_id: str) -> list[dict[str, JsonValue]]:
        """Return the stored rows. ONLY `subledger.scoring` may call this (SPEC-007)."""
        directory = self._task_dir("holdout", task) / "predictions"
        path = directory / f"{safe_segment(run_id)}.jsonl"
        if not path.is_file():
            return []
        return [_PREDICTION.validate_json(line) for line in path.read_bytes().split(b"\n") if line]

    def write_outputs(self, task: str, ref: str, rows: Sequence[dict[str, JsonValue]]) -> None:
        """Write `outputs/<task>/<ref>.jsonl`: raw `predict run` items (REQ-013-35)."""
        _write_jsonl(self._task_dir("outputs", task) / f"{safe_segment(ref)}.jsonl", rows)

    def write_traceback(self, text: str) -> None:
        """Write `logs/<id>.log`: the traceback of an `E_INTERNAL` (SPEC-002 section 1.3).

        A traceback can hold row text, so this is the only place it is written.
        """
        directory = self.root / "logs"
        private_mkdir(directory)
        data = text.encode("utf-8", errors="backslashreplace")
        atomic_write_bytes(directory / f"{random_id('err')}.log", data, mode=0o600)

    # Carve staging (SPEC-006 section 1.6). Only `subledger.data.holdout` calls these.

    def carve_record(self, task: str) -> CarveRecord | None:
        with self._transaction() as con:
            row = con.execute(
                "SELECT state, source_name, source_sha256, ds_id, started_at "
                "FROM carves WHERE task = ?",
                (task,),
            ).fetchone()
        if row is None:
            return None
        state, source_name, source_sha256, ds_id, started_at = row
        return CarveRecord(
            task=task,
            state=state,
            source_name=source_name,
            source_sha256=source_sha256,
            ds_id=ds_id,
            started_at=started_at,
        )

    def carve_context(self, task: str) -> dict[str, JsonValue]:
        """Return what `begin_carve` stored for a resume."""
        text = self._meta(f"carve:{task}")
        if text is None:
            raise _invalid("The pending carve has no resume record.")
        context: dict[str, JsonValue] = json.loads(text)
        return context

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
        safe_segment(task)
        safe_segment(source_name)
        try:
            with self._transaction() as con:
                con.execute(
                    "INSERT INTO carves VALUES (?, 'pending', ?, ?, ?, ?)",
                    (task, source_name, source_sha256, ds_id, _now()),
                )
                con.execute(
                    "INSERT INTO meta VALUES (?, ?)",
                    (f"carve:{task}", canonical_json(context).decode()),
                )
        except sqlite3.IntegrityError as err:
            raise SubledgerError(
                ErrorCode.E_HOLDOUT_NOT_LOCKED,
                "carve pending, resume with --resume",
                "Run data carve again with --resume.",
            ) from err

    def stage_holdout(self, task: str, rows: Sequence[HoldoutRow]) -> None:
        if self._frozen(task) is not None:
            raise _locked_error()
        _write_jsonl(self._staged_file(task), [row.model_dump(mode="json") for row in rows])

    def has_holdout_rows(self, task: str) -> bool:
        """True when holdout rows are staged or already in place."""
        return self._staged_file(task).is_file() or self._holdout_file(task).is_file()

    def seal_source(self, task: str, source: Path, sha256: str) -> None:
        """Copy `source` into `sealed/<task>/` and verify the digest before the final name."""
        directory = self._task_dir("sealed", task)
        private_mkdir(directory)
        name = safe_segment(source.name)
        partial = directory / f"{name}.partial"
        partial.unlink(missing_ok=True)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
        with source.open("rb") as reader, os.fdopen(os.open(partial, flags, 0o600), "wb") as writer:
            shutil.copyfileobj(reader, writer)
            writer.flush()
            os.fsync(writer.fileno())
        partial.chmod(0o600)
        if sha256_file(partial) != sha256:
            partial.unlink()
            raise _invalid("source_digest_mismatch: the copy does not match the source file.")
        partial.replace(directory / name)

    def sealed_matches(self, task: str) -> bool | None:
        """Whether the sealed copy has the recorded digest. None when there is no sealed copy.

        The path stays in this module: no caller opens a protected file (REQ-001-28).
        """
        record = self.carve_record(task)
        if record is None:
            return None
        path = self._task_dir("sealed", task) / safe_segment(record.source_name)
        if not path.is_file():
            return None
        return sha256_file(path) == record.source_sha256

    def verify_holdout_rows(self, task: str, holdout_hash: str) -> None:
        """`E_VALIDATION` unless the rows that would be locked are exactly the expected ones."""
        staged = self._staged_file(task)
        path = staged if staged.is_file() else self._holdout_file(task)
        if not path.is_file():
            raise _invalid("The staged holdout rows are missing.")
        if content_id("hh", [*sorted(row.row_id for row in _read_rows(path))]) != holdout_hash:
            raise _invalid("The holdout rows in the store differ from the rows of this file.")

    def promote_holdout(self, task: str, holdout_hash: str) -> None:
        """Move staged rows to `holdout/<task>/rows.jsonl` and remove the staging directory."""
        self.verify_holdout_rows(task, holdout_hash)
        staged = self._staged_file(task)
        if staged.is_file():
            final = self._holdout_file(task)
            private_mkdir(final.parent)
            staged.replace(final)
        shutil.rmtree(staged.parent, ignore_errors=True)

    # The later import (SPEC-006 section 1.4). Only `subledger.data` calls this.

    def filter_excluded(self, task: str, rows: Sequence[SplitKeys]) -> list[bool]:
        """Say, per row, whether the frozen split sends a later row to the holdout.

        The frozen split method picks the key: the time value for `time`, the group key for `group`
        and the row id for `random`. A `time` split raises `E_VALIDATION` for a row with no time.
        The answer follows from the frozen split and the salt alone. No holdout row is read, so it
        says nothing about what the holdout holds (REQ-006-15).
        """
        locked = self._frozen(task)
        if locked is None:
            raise SubledgerError(
                ErrorCode.E_HOLDOUT_NOT_LOCKED, "The holdout of this task is not locked."
            )
        split = locked[0].split
        method = split.get("method")
        if method == "time":
            cutoff = split.get("cutoff")
            if not isinstance(cutoff, dict):
                raise _invalid("The frozen time split has no cutoff.")
            holdout_cut = str(cutoff["holdout_cut"])
            times = [row.time for row in rows if row.time is not None]
            if len(times) != len(rows):
                raise _invalid("A row has no time value, and the frozen split is by time.")
            return [time >= holdout_cut for time in times]
        if method == "group":
            keys = [row.group_key for row in rows]
        elif method == "random":
            keys = [row.row_id for row in rows]
        else:
            raise _invalid("The frozen split names no known method.")
        start = int(str(split["train"])) + int(str(split["dev"]))
        return [self.bucket(key) >= start for key in keys]

    # Promotion (SPEC-007 section 1.6). Only `subledger.scoring` calls these.

    def write_receipt(self, receipt: Receipt) -> None:
        """Keep the receipt of one report of one run, replacing an earlier one.

        Identical runs share a report id, so the key is `(report_id, run_id)` (SPEC-007 1.6).
        """
        values = receipt.model_dump()
        columns = ", ".join(values)
        marks = ", ".join("?" for _ in values)
        with self._transaction() as con:
            con.execute(
                f"INSERT OR REPLACE INTO receipts ({columns}, created_at) "  # noqa: S608 - field names
                f"VALUES ({marks}, ?)",
                (*values.values(), _now()),
            )

    def get_receipt(self, *, report_id: str, run_id: str) -> Receipt | None:
        """Return the receipt of one report of one run, or None."""
        columns = list(Receipt.model_fields)
        with self._transaction() as con:
            row = con.execute(
                f"SELECT {', '.join(columns)} FROM receipts "  # noqa: S608 - field names
                "WHERE report_id = ? AND run_id = ?",
                (report_id, run_id),
            ).fetchone()
        return None if row is None else Receipt.model_validate(dict(zip(columns, row, strict=True)))

    def insert_champion_with_audit(
        self, *, task: str, run_id: str, report_id: str, spec_hash: str
    ) -> ChampionRecord:
        """Insert one `champions` row and one `approvals` row in one transaction (REQ-007-23).

        The audit row holds the digest of a random record id. The id is not kept and no command
        accepts it as authority (REQ-007-20).
        """
        champion = ChampionRecord(
            task=task, run_id=run_id, report_id=report_id, spec_hash=spec_hash, promoted_at=_now()
        )
        record_sha256 = sha256_bytes(random_id("apr").encode("utf-8"))
        with self._transaction() as con:
            con.execute(
                "INSERT INTO champions (task, run_id, report_id, spec_hash, promoted_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (task, run_id, report_id, spec_hash, champion.promoted_at),
            )
            con.execute(
                "INSERT INTO approvals (record_sha256, task, run_id, report_id, confirmed_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (record_sha256, task, run_id, report_id, champion.promoted_at),
            )
        return champion

    def champion(self, task: str) -> ChampionRecord | None:
        """Return the latest champion of a task, or None."""
        with self._transaction() as con:
            row = con.execute(
                "SELECT run_id, report_id, spec_hash, promoted_at FROM champions "
                "WHERE task = ? ORDER BY seq DESC LIMIT 1",
                (task,),
            ).fetchone()
        if row is None:
            return None
        run_id, report_id, spec_hash, promoted_at = row
        return ChampionRecord(
            task=task,
            run_id=run_id,
            report_id=report_id,
            spec_hash=spec_hash,
            promoted_at=promoted_at,
        )

    # T2 (SPEC-007 REQ-007-43). The T2 setup records the user that agents run as.

    def set_agent_user(self, user: str) -> None:
        with self._transaction() as con:
            con.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (_AGENT_USER_KEY, user))

    def agent_user(self) -> str | None:
        """Return the recorded agent user, or None when T2 was never set up."""
        return self._meta(_AGENT_USER_KEY)
