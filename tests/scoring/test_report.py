"""Report content, stamps and files. All data is synthetic."""

import json
import logging
import warnings
from collections.abc import Callable

import pytest

from subledger.scoring.models import COMPARATORS, Report, ScoringFailure
from subledger.scoring.report import scorer_hash
from subledger.testing.leakscan import scan
from tests.scoring.conftest import LABELS, Bench, payee_name, right, right_first


def _report(bench: Bench) -> Report:
    try:
        report = bench.evaluate().data
    except ScoringFailure as failure:
        report = failure.data
    assert isinstance(report, Report)
    return report


def test_req_007_05_report_has_no_row_content(
    make_bench: Callable[..., Bench],
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    """REQ-007-05: no holdout text, class name or per-row field leaves the protected store."""
    payees = ["zzsentinelpayee " + payee_name(i % 40) for i in range(120)]
    bench = make_bench(payees=payees, guesses={"tfidf_logreg": right_first(30)})
    caplog.set_level(logging.DEBUG)
    sentinels = ["zzsentinelpayee", "row_00007", *LABELS]
    # The test's own inputs under the run directory name labels, so only the outputs are scanned.
    with warnings.catch_warnings(record=True) as caught, pytest.raises(ScoringFailure) as failed:
        bench.evaluate()
    out = bench.run_dir.parent / "scanned"
    out.mkdir()
    for name in ("metrics.json", "report.json", "report.md"):
        (out / name).write_bytes((bench.run_dir / name).read_bytes())
    captured = capsys.readouterr()
    messages = [error.model_dump_json() for error in failed.value.errors]
    messages += [item.model_dump_json() for item in failed.value.warnings]

    hits = scan(
        out,
        sentinels,
        stdout=captured.out + "".join(messages),
        stderr=captured.err,
        log_records=caplog.records,
        warnings=caught,
    )

    assert hits == []
    predictions = list(bench.project.protected().root.rglob(f"{bench.run_id}.jsonl"))
    assert len(predictions) == 1  # per-row predictions stay in the protected store


def test_req_007_14_evidence_and_promotable(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-14: synthetic or failed evidence is never promotable."""
    bench = make_bench()
    result = bench.evaluate()
    smoke = result.data
    assert smoke is not None
    assert (smoke.evidence, smoke.gate.passed, smoke.promotable) == ("smoke", True, False)
    assert [item.code for item in result.warnings] == ["smoke_evidence"]
    lines = (bench.run_dir / "report.md").read_text("utf-8").splitlines()
    assert "smoke" in lines[1].lower()
    assert [line for line in lines if line][2] == "Gate: PASSED"

    real = _report(make_bench(provenance="real"))
    assert (real.evidence, real.promotable) == ("real", True)
    failed = _report(make_bench(provenance="real", guesses={"tfidf_logreg": right_first(30)}))
    assert (failed.evidence, failed.promotable) == ("real", False)


def test_req_007_15_report_id_deterministic(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-15: the same inputs give the same ID and metrics; a replay is not charged."""
    bench = make_bench()
    first = _report(bench)
    stored = (bench.run_dir / "metrics.json").read_bytes()
    second = _report(bench)

    assert first.report_id.startswith("rep_")
    assert (second.report_id, second.candidate) == (first.report_id, first.candidate)
    assert (bench.run_dir / "metrics.json").read_bytes() == stored
    assert len(bench.evaluations()) == 1


def test_req_007_29_tier_and_scorer_hash_stamped(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-29: the report names its tier and the scorer code that made it."""
    bench = make_bench()
    report = _report(bench)

    assert report.tier in ("T0", "T1")
    state = bench.project.protected().holdout_state("classify-expense")
    assert report.tier == ("T1" if state.carve_state == "complete" else "T0")
    assert report.scorer_hash == scorer_hash()
    assert len(report.scorer_hash) == 64
    first = (bench.run_dir / "report.md").read_text("utf-8").splitlines()[0]
    assert report.tier in first
    assert "an agent in the loop is not isolated from the holdout" in first
    data = json.loads((bench.run_dir / "report.json").read_text("utf-8"))
    assert (data["tier"], data["scorer_hash"]) == (report.tier, report.scorer_hash)


def test_req_007_30_baselines_table_present(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-30: every comparator is in the report beside the candidate."""
    bench = make_bench()
    report = _report(bench)

    assert [row.rung for row in report.baselines] == list(COMPARATORS)
    for row in [report.candidate, *report.baselines]:
        assert {"accuracy", "macro_f1", "accuracy_at_coverage"} <= set(row.metrics)
    table = [
        line
        for line in (bench.run_dir / "report.md").read_text("utf-8").splitlines()
        if "|" in line
    ]
    for rung in ("tfidf_logreg", *COMPARATORS):
        assert any(rung in line for line in table)


def test_req_007_38_increment_over_payee_lookup(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-38: candidate minus payee lookup on the same rows, reported as it is."""

    def reject_most(i: int, truth: str) -> tuple[str | None, float]:
        return truth, 0.9 if i < 90 else 0.1

    report = _report(make_bench(guesses={"payee_lookup": reject_most, "tfidf_logreg": right}))
    increment = report.increment
    assert increment.versus == "payee_lookup"
    assert increment.reviews_saved_per_100.value == pytest.approx(25.0)
    assert increment.accepted_errors_per_100.value == 0.0
    for delta in (increment.reviews_saved_per_100, increment.accepted_errors_per_100):
        assert delta.lower is not None
        assert delta.upper is not None
        assert delta.lower <= delta.value <= delta.upper
    # Train holds 20 of the 40 payees, so each novelty group has 20 units.
    assert increment.by_novelty is not None
    assert sorted(increment.by_novelty) == ["new", "repeat"]

    few = _report(make_bench(payees=[payee_name(i % 30) for i in range(120)]))
    assert few.increment.by_novelty is None  # only 10 new payees

    # A negative increment does not fail the gate by itself.
    behind = make_bench(guesses={"payee_lookup": right, "tfidf_logreg": right})
    assert _report(behind).increment.reviews_saved_per_100.value == 0.0

    def mostly(i: int, truth: str) -> tuple[str | None, float]:
        return truth, 0.9 if i < 100 else 0.1

    lower = make_bench(
        guesses={
            "payee_lookup": right_first(100),
            "tfidf_logreg": mostly,
        }
    )
    result = _report(lower)
    assert result.increment.reviews_saved_per_100.value < 0
    assert result.gate.passed
