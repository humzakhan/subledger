"""`eval.run` refusals, quota and thresholds. All data is synthetic."""

import traceback
from collections.abc import Callable

import pytest
from pydantic import JsonValue

from subledger.backends.threshold import decide
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.scoring.models import RUNGS, Report, ScoringFailure
from subledger.scoring.quota import Charge, charge_quota
from subledger.storage.protected import ProtectedStore
from subledger.storage.records import HoldoutRow
from tests.scoring.conftest import DEFAULT_GATE, TASK, Bench, Guess, right, right_first

OUTPUTS = ("metrics.json", "report.json", "report.md")


def _refused(bench: Bench) -> SubledgerError:
    with pytest.raises(SubledgerError) as caught:
        bench.evaluate()
    return caught.value


def _wrote_nothing(bench: Bench) -> bool:
    return not any((bench.run_dir / name).exists() for name in OUTPUTS)


def _report(bench: Bench) -> Report:
    try:
        report = bench.evaluate().data
    except ScoringFailure as failure:
        report = failure.data
    assert isinstance(report, Report)
    return report


def test_req_007_02_requires_locked_holdout(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-02: no locked holdout, no report file."""
    bench = make_bench(lock=False)
    assert _refused(bench).code is ErrorCode.E_HOLDOUT_NOT_LOCKED
    assert _wrote_nothing(bench)


def test_req_007_03_quota_enforced_and_recorded(
    make_bench: Callable[..., Bench], monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-007-03: each new evaluation is charged; a replay is not; the quota refuses."""
    bench = make_bench(quota=1)
    report = _report(bench)
    assert bench.evaluations() == [(bench.run_id, report.report_id)]

    assert _report(bench) == report
    assert len(bench.evaluations()) == 1

    (bench.run_dir / "report.json").unlink()  # a lost report is a new evaluation

    def unread(store: ProtectedStore, task: str) -> list[HoldoutRow]:
        raise AssertionError("the holdout was read before the quota was charged")

    with monkeypatch.context() as patched:  # the charge comes first, so no row is read
        patched.setattr(ProtectedStore, "holdout_read", unread)
        assert _refused(bench).code is ErrorCode.E_HOLDOUT_QUOTA
    assert not (bench.run_dir / "report.json").exists()
    assert len(bench.evaluations()) == 1
    # The charge tests the count itself, so a call that races past the early refusal is stopped.
    store = bench.project.protected()
    holdout_hash = store.holdout_state(TASK).holdout_hash
    assert holdout_hash is not None
    charge = Charge(TASK, bench.run_id, "synthetic", holdout_hash, "synthetic")
    with pytest.raises(SubledgerError) as spent:
        charge_quota(store, charge, "2026-01-01T00:00:00Z")
    assert spent.value.code is ErrorCode.E_HOLDOUT_QUOTA
    assert len(bench.evaluations()) == 1

    # A failed gate is charged.
    failing = make_bench(guesses={"tfidf_logreg": right_first(30)})
    failed = _report(failing)
    assert not failed.gate.passed
    assert failing.evaluations() == [(failing.run_id, failed.report_id)]

    # So is an error after the read. No cause is chained, so no row text reaches a traceback.
    broken = make_bench()

    def fail(inputs: object) -> list[dict[str, JsonValue]]:
        raise RuntimeError("synthetic predictor fault")

    broken.predictors["tfidf_logreg"].predict = fail
    error = _refused(broken)
    assert (error.code, error.__cause__, error.__suppress_context__) == (
        ErrorCode.E_INTERNAL,
        None,
        True,
    )
    assert "synthetic predictor fault" not in "".join(traceback.format_exception(error))
    assert "synthetic" not in error.message
    assert broken.evaluations() == [(broken.run_id, "")]
    assert _wrote_nothing(broken)

    # A typed error keeps its own code.
    typed = make_bench()
    refusal = SubledgerError(ErrorCode.E_VALIDATION, "The store is damaged.")

    def refuse(inputs: object) -> list[dict[str, JsonValue]]:
        raise refusal

    typed.predictors["tfidf_logreg"].predict = refuse
    assert _refused(typed) is refusal


def test_req_007_32_gate_changed_since_lock_refused(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-32: a changed gate is refused before the holdout is read or charged."""
    bench = make_bench()
    bench.set_gate({**DEFAULT_GATE, "floors": {"macro_f1": 0.1}})

    error = _refused(bench)

    assert (error.code, error.message) == (ErrorCode.E_GATE_FAILED, "gate changed since lock")
    assert bench.evaluations() == []
    assert _wrote_nothing(bench)
    assert not list((bench.project.protected().root / "holdout" / TASK).glob("predictions/*"))

    # A run trained under another spec is refused too, with the task file as it was at lock.
    other = make_bench(trained_spec_hash="ts_another")
    error = _refused(other)
    assert (error.code, error.message) == (
        ErrorCode.E_GATE_FAILED,
        "run trained under another spec",
    )
    assert other.evaluations() == []
    assert _wrote_nothing(other)


def test_req_007_37_frozen_threshold_and_automation_reasons(
    make_bench: Callable[..., Bench],
) -> None:
    """REQ-007-37: the artifact's frozen threshold, applied with `decide`."""
    confidences = [i / 120 for i in range(120)]

    def shifted(i: int, truth: str) -> tuple[str | None, float]:
        return truth, confidences[i]

    def flat(_i: int, truth: str) -> tuple[str | None, float]:
        return truth, 0.4

    guesses: dict[str, Guess] = {"tfidf_logreg": shifted, "majority": flat}
    bench = make_bench(guesses=guesses, thresholds={"tfidf_logreg": 0.25, "majority": 0.4})
    report = _report(bench)

    rows = {row.rung: row.automation for row in [report.candidate, *report.baselines]}
    assert sorted(rows) == sorted(RUNGS)
    assert rows["tfidf_logreg"].threshold == 0.25
    assert rows["tfidf_logreg"].n_accepted == sum(decide(c, 0.25) for c in confidences)
    assert rows["majority"].n_accepted == sum(decide(0.4, 0.4) for _ in confidences)
    assert rows["tfidf_logreg"].n_review == 120 - rows["tfidf_logreg"].n_accepted

    low = make_bench(thresholds={"tfidf_logreg": None}, guesses={"tfidf_logreg": right})
    codes = {reason.code for reason in _report(low).gate.reasons}
    assert {"no_automation", "coverage_below_minimum"} <= codes

    some = make_bench(guesses=guesses, thresholds={"tfidf_logreg": 0.75})
    partial = _report(some)
    codes = {reason.code for reason in partial.gate.reasons}
    assert "coverage_below_minimum" in codes
    assert "no_automation" not in codes

    # A changed threshold breaks the manifest: nothing is read or charged.
    changed = make_bench()
    (changed.run_dir / "artifacts" / "tfidf_logreg" / "decision.json").write_text("{}", "utf-8")
    assert _refused(changed).code is ErrorCode.E_VALIDATION
    assert changed.evaluations() == []
