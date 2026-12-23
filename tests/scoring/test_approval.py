"""The audit row of a human confirmation. All data is synthetic."""

import inspect
import re
from collections.abc import Callable

import pytest

from subledger.core.errors import ErrorCode
from subledger.scoring.models import ScoringFailure
from subledger.scoring.promote import promote
from tests.scoring.conftest import TASK, Bench, FakeTty


def test_req_007_20_token_hashed_bound_and_expiring(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-20: a confirmed human step MUST write an `approvals` audit row in the protected
    store: the SHA-256 of a random record id, the `(task, run_id, report_id)` it confirmed and
    `confirmed_at`. No value from it is ever accepted as authority by a command."""
    bench = make_bench(provenance="real")
    report = bench.evaluate().data
    assert report is not None
    promote(bench.project, TASK, bench.run_id, tty=FakeTty(f"promote {bench.run_id}\n"))

    db = bench.project.protected().connect()
    try:
        cursor = db.execute("SELECT * FROM approvals")
        columns = [column[0] for column in cursor.description]
        (values,) = cursor.fetchall()
    finally:
        db.close()
    row = dict(zip(columns, values, strict=True))
    assert set(row) == {"seq", "record_sha256", "task", "run_id", "report_id", "confirmed_at"}
    assert re.fullmatch(r"[0-9a-f]{64}", row["record_sha256"])
    assert (row["task"], row["run_id"], row["report_id"]) == (TASK, bench.run_id, report.report_id)
    assert row["confirmed_at"]

    # The record is spent: no parameter takes it, and typing it confirms nothing.
    assert list(inspect.signature(promote).parameters) == ["project", "task", "run_id", "tty"]
    with pytest.raises(ScoringFailure) as refused:
        promote(bench.project, TASK, bench.run_id, tty=FakeTty(f"{row['record_sha256']}\n"))
    assert refused.value.errors[0].code is ErrorCode.E_APPROVAL_REQUIRED
