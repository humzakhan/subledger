"""`model promote` refusals in M0. All data is synthetic."""

from collections.abc import Callable

import pytest

from subledger.core.errors import SubledgerError
from subledger.core.exitcodes import exit_code_for
from subledger.scoring.models import ScoringFailure
from subledger.scoring.promote import promote
from tests.scoring.conftest import TASK, Bench, right_first


def _refusal(bench: Bench, run_id: str | None = None) -> SubledgerError | ScoringFailure:
    with pytest.raises((SubledgerError, ScoringFailure)) as refused:
        promote(bench.project, TASK, run_id or bench.run_id)
    return refused.value


def _code(bench: Bench, run_id: str | None = None) -> tuple[str, str]:
    raised = _refusal(bench, run_id)
    error = raised.errors[0] if isinstance(raised, ScoringFailure) else raised.to_item()
    return error.code.value, error.message


def _exit_and_warnings(bench: Bench) -> tuple[int, list[str]]:
    raised = _refusal(bench)
    assert isinstance(raised, ScoringFailure)
    return exit_code_for(raised.errors), [warning.code for warning in raised.warnings]


def _champions(bench: Bench) -> int:
    db = bench.project.protected().connect()
    try:
        return int(db.execute("SELECT count(*) FROM champions").fetchone()[0])
    finally:
        db.close()


def test_req_007_33_promote_refusals_and_no_champion(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-33: each refusal has its code, and no champion row is ever written."""
    unscored = make_bench()
    assert _code(unscored)[0] == "E_RUN_NOT_FOUND"
    assert _code(unscored, "run_missing")[0] == "E_RUN_NOT_FOUND"

    smoke = make_bench()
    smoke.evaluate()
    assert _code(smoke)[0] == "E_GATE_EVIDENCE_NOT_REAL"
    assert _exit_and_warnings(smoke) == (4, ["smoke_evidence"])

    # Smoke comes before a failed gate (section 1.6, rows 2 and 3).
    both = make_bench(guesses={"tfidf_logreg": right_first(30)})
    with pytest.raises(ScoringFailure):
        both.evaluate()
    assert _code(both)[0] == "E_GATE_EVIDENCE_NOT_REAL"
    assert _exit_and_warnings(both) == (4, ["smoke_evidence"])

    failed = make_bench(provenance="real", guesses={"tfidf_logreg": right_first(30)})
    with pytest.raises(ScoringFailure):
        failed.evaluate()
    assert _code(failed)[0] == "E_GATE_FAILED"

    passed = make_bench(provenance="real")
    passed.evaluate()
    assert _code(passed)[0] == "E_APPROVAL_REQUIRED"
    assert _exit_and_warnings(passed) == (6, [])

    stale = make_bench(provenance="real")
    stale.evaluate()
    db = stale.project.protected().connect()
    try:
        db.execute("UPDATE frozen SET spec_hash = 'changed'")
        db.commit()
    finally:
        db.close()
    assert _code(stale) == ("E_GATE_FAILED", "report is stale")

    benches = (unscored, smoke, both, failed, passed, stale)
    assert [_champions(bench) for bench in benches] == [0] * 6
