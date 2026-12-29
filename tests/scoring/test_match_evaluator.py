"""The report counts of an evaluation. All data is synthetic."""

import json
from collections.abc import Callable

import pytest
from pydantic import ValidationError

from subledger.scoring.models import Report
from subledger.scoring.report import report_id_for
from tests.scoring.conftest import Bench


def test_req_007_51_report_counts(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-51: the report states how many evaluations this holdout was charged before it.

    Stage A covers the Classify report. The Match counts need the Match path of `eval.run`.
    """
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
