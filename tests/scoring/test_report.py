"""Report content, stamps and files. All data is synthetic."""

import json
import logging
import warnings
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import ValidationError

import subledger
from subledger.scoring.models import COMPARATORS, Report, ScoringFailure
from subledger.scoring.report import read_report, render_markdown, report_id_for, scorer_hash
from subledger.testing.leakscan import scan
from tests.scoring.conftest import ENVIRONMENT, LABELS, Bench, payee_name, right, right_first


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

    positions = [
        lines.index("Gate: PASSED"),
        next(i for i, line in enumerate(lines) if line.startswith("| rung |")),
        lines.index("## Incremental automation over payee_lookup"),
        lines.index("## Lineage"),
    ]
    assert positions == sorted(positions)

    # A failed gate on smoke evidence carries the same warning (section 1.5).
    with pytest.raises(ScoringFailure) as refused:
        make_bench(guesses={"tfidf_logreg": right_first(30)}).evaluate()
    assert [warning.code for warning in refused.value.warnings] == ["smoke_evidence"]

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

    # Another run on the same holdout and artifacts, at another time: a new score, the same ID.
    other = make_bench()
    again = other.evaluate(day=9).data
    assert again is not None
    assert again.run_id != first.run_id
    assert again.generated_at != first.generated_at
    assert again.report_id == first.report_id
    assert (again.candidate, again.baselines) == (first.candidate, first.baselines)
    assert again.increment == first.increment


def test_req_007_29_tier_and_scorer_hash_stamped(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-29: the report names its tier and the scorer code that made it."""
    bench = make_bench()
    report = _report(bench)

    assert report.tier == "T0"  # locked without a carve
    assert _report(make_bench(carved=True)).tier == "T1"
    assert report.scorer_hash == scorer_hash()
    assert len(report.scorer_hash) == 64
    package = Path(subledger.__file__).parent
    hashed = sorted((package / "scoring").glob("*.py"), key=lambda path: path.name)
    shared = (
        "backends/threshold.py",
        "backends/links.py",
        "backends/builtin_predictors.py",
        "backends/installed.py",
        "shapes/classify.py",
        "shapes/match.py",
    )
    hashed += [package / name for name in shared]
    assert report.scorer_hash == sha256(b"".join(path.read_bytes() for path in hashed)).hexdigest()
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

    def one_wrong_in_review(i: int, truth: str) -> tuple[str | None, float]:
        return ("wrong", 0.1) if i == 119 else (truth, 0.9)

    guesses = {"payee_lookup": reject_most, "tfidf_logreg": one_wrong_in_review}
    report = _report(make_bench(guesses=guesses))
    increment = report.increment
    assert increment.versus == "payee_lookup"
    assert increment.reviews_saved_per_100.value == pytest.approx(100 * 29 / 120)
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


def test_req_007_17_lineage_complete(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-17: `Lineage` MUST have every field set; `library_versions`, `gpu_name`,
    `driver_version` and `seeds` are copied from the candidate's artifact manifest."""
    lineage = _report(make_bench()).lineage

    assert [name for name, value in lineage.model_dump().items() if value in (None, "", {})] == []
    assert lineage.library_versions == ENVIRONMENT["library_versions"]
    assert (lineage.gpu_name, lineage.driver_version) == ("synthetic-gpu", "000.00")
    assert lineage.seeds == ENVIRONMENT["seeds"]


# SYNTHETIC: `report.json` of the default bench, written by scorer version 3 before this change.
REPORT_V3 = Path(__file__).parent / "fixtures" / "report_v3.json"


def test_req_007_50_version_3_report_loads(
    make_bench: Callable[..., Bench], tmp_path: Path
) -> None:
    """REQ-007-50: a version 3 report still loads, and Classify numbers have not changed."""
    (tmp_path / "report.json").write_bytes(REPORT_V3.read_bytes())
    old, _ = read_report(tmp_path)
    assert old.scorer_version == "3"
    assert report_id_for(old) == old.report_id
    assert (old.n_cases, old.n_distinct_unit_values, old.n_prior_evaluations) == (None,) * 3
    assert "## Incremental automation over payee_lookup" in render_markdown(old)
    assert report_id_for(old.model_copy(update={"n_units": old.n_units + 1})) != old.report_id
    # The id of a version 3 report does not cover the new fields, so it must not hold them.
    for name in ("n_cases", "n_distinct_unit_values", "n_prior_evaluations"):
        with pytest.raises(ValidationError):
            Report.model_validate(old.model_dump() | {name: 1})

    new = _report(make_bench())
    kept = {
        "candidate",
        "baselines",
        "increment",
        "gate_inputs",
        "gate",
        "n_holdout",
        "holdout_hash",
        "sampling_unit",
        "n_units",
        "n_unscored_classes",
        "evidence",
        "promotable",
        "split",
    }
    assert new.scorer_version == "4"
    assert new.model_dump(include=kept) == old.model_dump(include=kept)
