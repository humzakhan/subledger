"""The holdout evaluation quota in the protected `holdout_evals` table (REQ-007-03)."""

from contextlib import closing
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

from subledger.core.errors import ErrorCode, SubledgerError

if TYPE_CHECKING:
    from subledger.storage.protected import ProtectedStore

__all__ = [
    "Charge",
    "Charged",
    "Recorded",
    "charge_quota",
    "record_report_id",
    "recorded_evaluation",
    "refuse_used_up",
]

_USED: Final = "SELECT COUNT(*) FROM holdout_evals WHERE task = ? AND holdout_hash = ?"


@dataclass(frozen=True, slots=True)
class Charge:
    """What one quota row is keyed on."""

    task: str
    run_id: str
    spec_hash: str
    holdout_hash: str
    scorer_hash: str


@dataclass(frozen=True, slots=True)
class Charged:
    """The quota row just written, and how many came before it on this holdout."""

    seq: int
    n_prior: int


@dataclass(frozen=True, slots=True)
class Recorded:
    """The latest scored quota row of a charge, and how many rows came before it."""

    report_id: str
    n_prior: int


def recorded_evaluation(store: "ProtectedStore", charge: Charge) -> Recorded | None:
    with closing(store.connect()) as db:
        row = db.execute(
            "SELECT report_id, (SELECT COUNT(*) FROM holdout_evals AS p WHERE p.task = e.task"
            " AND p.holdout_hash = e.holdout_hash AND p.seq < e.seq)"
            " FROM holdout_evals AS e WHERE task = ? AND run_id = ? AND spec_hash = ?"
            " AND holdout_hash = ? AND scorer_hash = ? AND report_id != ''"
            " ORDER BY seq DESC LIMIT 1",
            (charge.task, charge.run_id, charge.spec_hash, charge.holdout_hash, charge.scorer_hash),
        ).fetchone()
    return None if row is None else Recorded(report_id=str(row[0]), n_prior=int(row[1]))


def _used_up() -> SubledgerError:
    return SubledgerError(ErrorCode.E_HOLDOUT_QUOTA, "The holdout evaluation quota is used up.")


def refuse_used_up(store: "ProtectedStore", charge: Charge) -> None:
    """Refuse a used-up quota by a count alone, so that no later check can read a holdout row
    without a charge (REQ-007-03). `charge_quota` repeats the test in its own transaction."""
    quota = store.controls().holdout_eval_quota
    with closing(store.connect()) as db:
        used = db.execute(_USED, (charge.task, charge.holdout_hash)).fetchone()[0]
    if used >= quota:
        raise _used_up()


def charge_quota(store: "ProtectedStore", charge: Charge, ts: str) -> Charged:
    """Check the quota and insert the row in one transaction, before the holdout is read."""
    quota = store.controls().holdout_eval_quota
    with closing(store.connect()) as db:
        db.isolation_level = None
        db.execute("BEGIN IMMEDIATE")
        used = db.execute(_USED, (charge.task, charge.holdout_hash)).fetchone()[0]
        if used >= quota:
            db.execute("ROLLBACK")
            raise _used_up()
        seq = db.execute(
            "INSERT INTO holdout_evals(task, run_id, ts, spec_hash, holdout_hash, scorer_hash,"
            " report_id) VALUES (?, ?, ?, ?, ?, ?, '')",
            (
                charge.task,
                charge.run_id,
                ts,
                charge.spec_hash,
                charge.holdout_hash,
                charge.scorer_hash,
            ),
        ).lastrowid
        db.execute("COMMIT")
    if seq is None:  # pragma: no cover - SQLite always returns the rowid of an insert
        raise SubledgerError(ErrorCode.E_INTERNAL, "The quota row was not written.")
    return Charged(seq=seq, n_prior=int(used))


def record_report_id(store: "ProtectedStore", seq: int, report_id: str) -> None:
    with closing(store.connect()) as db, db:
        db.execute("UPDATE holdout_evals SET report_id = ? WHERE seq = ?", (report_id, seq))
