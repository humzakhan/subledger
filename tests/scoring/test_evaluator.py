"""`eval.run` refusals, quota and thresholds. All data is synthetic."""

from collections.abc import Callable

import pytest

from subledger.backends.threshold import decide
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.scoring.models import RUNGS, Report, ScoringFailure
from tests.scoring.conftest import DEFAULT_GATE, TASK, Bench, Guess, right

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


def test_req_007_03_quota_enforced_and_recorded(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-03: each new evaluation is charged; a replay is not; the quota refuses."""
    bench = make_bench(quota=1)
    report = _report(bench)
    assert bench.evaluations() == [(bench.run_id, report.report_id)]

    assert _report(bench) == report
    assert len(bench.evaluations()) == 1

    (bench.run_dir / "report.json").unlink()  # a lost report is a new evaluation
    assert _refused(bench).code is ErrorCode.E_HOLDOUT_QUOTA
    assert _wrote_nothing(bench) or not (bench.run_dir / "report.json").exists()
    assert len(bench.evaluations()) == 1


def test_req_007_32_gate_changed_since_lock_refused(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-32: a changed gate is refused before the holdout is read or charged."""
    bench = make_bench()
    bench.set_gate({**DEFAULT_GATE, "floors": {"macro_f1": 0.1}})

    error = _refused(bench)

    assert (error.code, error.message) == (ErrorCode.E_GATE_FAILED, "gate changed since lock")
    assert bench.evaluations() == []
    assert _wrote_nothing(bench)
    assert not list((bench.project.protected().root / "holdout" / TASK).glob("predictions/*"))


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
