"""`eval.run` on Match runs, and the report counts of an evaluation. All data is synthetic."""

import json
from collections.abc import Callable, Sequence
from pathlib import Path

import duckdb
import pytest
from pydantic import ValidationError

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import canonical_json
from subledger.scoring.match_rows import match_dev_metrics
from subledger.scoring.models import Report, ScoringFailure
from subledger.scoring.report import report_id_for
from subledger.storage.records import HoldoutRow
from tests.scoring.conftest import Bench
from tests.scoring.match_bench import (
    CASES,
    SERVING,
    MatchBench,
    build_match_bench,
    record_id,
    set_output_kind,
)


def _write_dev_cases(path: Path, rows: Sequence[HoldoutRow]) -> None:
    """Write `dev.parquet` from synthetic case rows."""
    with duckdb.connect() as db:
        db.execute("CREATE TABLE dev(row_id VARCHAR, input_json VARCHAR, label_json VARCHAR)")
        db.executemany(
            "INSERT INTO dev VALUES (?, ?, ?)",
            [
                [row.row_id, canonical_json(row.input).decode(), json.dumps(row.label)]
                for row in rows
            ],
        )
        db.execute(f"COPY dev TO '{path}' (FORMAT parquet)")


def _check_dev_metrics(tmp_path: Path, bench: MatchBench, report: Report) -> None:
    # The dev metrics of one rung score dev cases with the same functions.
    dev_path = tmp_path / "dev.parquet"
    _write_dev_cases(dev_path, bench.rows)
    dev = match_dev_metrics(
        "exact_rule",
        bench.run_dir / "artifacts" / "exact_rule",
        dev_path,
        ["amount"],
        load=lambda directory: bench.predictors[directory.name],
    )
    assert (dev.dev_correct, dev.n_dev, dev.threshold) == (CASES // 2, CASES, 0.5)
    assert dev.metrics == report.baselines[1].metrics
    assert dev.automation == report.baselines[1].automation
    set_output_kind(bench.run_dir / "artifacts" / "no_link", "label")
    with pytest.raises(SubledgerError) as refused:
        match_dev_metrics(
            "no_link",
            bench.run_dir / "artifacts" / "no_link",
            dev_path,
            ["amount"],
            load=lambda directory: bench.predictors[directory.name],
        )
    assert refused.value.code is ErrorCode.E_VALIDATION


def test_req_007_49_scores_and_refuses_wrong_kind(
    tmp_path: Path, make_bench: Callable[..., Bench]
) -> None:
    """REQ-007-49: a Match run is scored against `no_link` and `exact_rule`; a wrong
    `output_kind` is refused before the quota charge."""
    bench = build_match_bench(tmp_path / "scored")
    result = bench.evaluate()
    report = result.data
    assert isinstance(report, Report)
    assert report.gate.passed
    assert report.sampling_unit == "match_unit"
    assert report.candidate.rung == report.gate_inputs.candidate == SERVING
    assert [row.rung for row in report.baselines] == ["no_link", "exact_rule"]
    assert report.gate_inputs.comparators == ["no_link", "exact_rule"]
    assert (report.n_holdout, report.n_units) == (4 * CASES, CASES)  # records, linked units
    recall = report.candidate.metrics["unit_recall"]
    assert (recall.num, recall.den) == (CASES - 3, CASES)
    assert report.increment.versus == "exact_rule"
    # The rule sends 30 of the 120 units to review; the candidate sends none.
    assert report.increment.reviews_saved_per_100.value == 25.0
    assert report.increment.sufficient
    assert report.increment.by_novelty is None
    assert report.n_unscored_classes == 0
    assert "rule_is_candidate" not in [warning.code for warning in result.warnings]
    assert bench.evaluations() == [bench.run_id]
    # The protected file holds each rung's links as its own threshold splits them.
    links = [[[record_id(i, "a"), record_id(i, "b")]] for i in range(CASES)]
    assert [
        (row["accepted"], row["review"])
        for row in bench.predictions()
        if row["rung"] == "exact_rule"
    ] == [(link, []) if i < CASES // 2 else ([], link) for i, link in enumerate(links)]

    # Too few units with a true link: the Match increment is marked as not enough evidence.
    few = build_match_bench(tmp_path / "few", min_units=CASES + 1)
    with pytest.raises(ScoringFailure) as short:
        few.evaluate()
    assert isinstance(short.value.data, Report)
    assert not short.value.data.increment.sufficient

    # With the rule as the candidate only `no_link` is left to beat, and the report says so.
    ruled = build_match_bench(tmp_path / "rule", serving="exact_rule")
    with pytest.raises(ScoringFailure) as failed:
        ruled.evaluate()
    rule_report = failed.value.data
    assert isinstance(rule_report, Report)
    # The rule links half the cases: below both floors, and never compared with itself.
    assert {reason.code for reason in rule_report.gate.reasons} == {"below_floor"}
    assert rule_report.increment.reviews_saved_per_100.value == 0
    assert "rule_is_candidate" in [warning.code for warning in failed.value.warnings]

    # A label artifact on a Match task, for a comparator or for the candidate, costs nothing.
    for rung in ("no_link", SERVING):
        wrong = build_match_bench(tmp_path / f"wrong_{rung}")
        set_output_kind(wrong.run_dir / "artifacts" / rung, "label")
        with pytest.raises(SubledgerError) as refused:
            wrong.evaluate()
        assert refused.value.code is ErrorCode.E_VALIDATION
        assert wrong.evaluations() == []
        assert not (wrong.run_dir / "report.json").exists()

    # And a links artifact on a Classify task.
    classify = make_bench()
    set_output_kind(classify.run_dir / "artifacts" / "tfidf_logreg", "links")
    with pytest.raises(SubledgerError) as refused:
        classify.evaluate()
    assert refused.value.code is ErrorCode.E_VALIDATION
    assert classify.evaluations() == []

    _check_dev_metrics(tmp_path, bench, report)


def test_req_007_51_report_counts(tmp_path: Path, make_bench: Callable[..., Bench]) -> None:
    """REQ-007-51: the report states how many evaluations this holdout was charged before it.
    A Match report also states its cases and distinct unit values, and holds no record ID.
    """
    match_bench = build_match_bench(tmp_path / "match")
    counted = match_bench.evaluate().data
    assert isinstance(counted, Report)
    assert (counted.n_prior_evaluations, counted.n_cases) == (0, CASES)
    assert counted.n_distinct_unit_values == 30  # 60 linked units, amounts repeat every 30
    (match_bench.run_dir / "report.json").unlink()
    again = match_bench.evaluate().data
    assert isinstance(again, Report)
    assert (again.n_prior_evaluations, again.report_id) == (1, counted.report_id)
    for name in ("report.json", "report.md", "metrics.json"):
        text = (match_bench.run_dir / name).read_text("utf-8")
        assert not any(mark in text for mark in ("rec_", "row_0", "case_0")), name

    bench = make_bench()
    first = bench.evaluate().data
    assert isinstance(first, Report)
    assert (first.n_prior_evaluations, first.n_cases, first.n_distinct_unit_values) == (
        0,
        None,
        None,
    )
    assert bench.evaluate().data == first  # a replay is not a new evaluation

    (bench.run_dir / "report.json").unlink()  # a lost report is scored and charged again
    second = bench.evaluate().data
    assert isinstance(second, Report)
    assert second.n_prior_evaluations == 1
    # The count is outside the body: the same score keeps its id.
    assert second.report_id == first.report_id == report_id_for(second)
    assert bench.evaluate().data == second
    assert len(bench.evaluations()) == 2
    assert "prior evaluations on this holdout: 1" in (bench.run_dir / "report.md").read_text(
        "utf-8"
    )

    # An edited count is not replayed: it is scored again, charged and counted.
    path = bench.run_dir / "report.json"
    edited = json.loads(path.read_text("utf-8")) | {"n_prior_evaluations": 0}
    path.write_text(json.dumps(edited), "utf-8")
    third = bench.evaluate().data
    assert isinstance(third, Report)
    assert (third.n_prior_evaluations, len(bench.evaluations())) == (2, 3)

    # A version 4 report states the count, and Match counts exactly when it is a Match report.
    body = third.model_dump()
    match = body | {
        "sampling_unit": "match_unit",
        "increment": body["increment"] | {"versus": "exact_rule"},
        "n_cases": 1,
        "n_distinct_unit_values": 1,
    }
    assert Report.model_validate(match).n_cases == 1
    for broken in (
        {name: value for name, value in body.items() if name != "n_prior_evaluations"},
        body | {"n_cases": 1},
        body | {"n_distinct_unit_values": 1},
        match | {"n_cases": None},
        match | {"n_distinct_unit_values": None},
    ):
        with pytest.raises(ValidationError):
            Report.model_validate(broken)
