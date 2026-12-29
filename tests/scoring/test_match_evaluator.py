"""The report counts of an evaluation. All data is synthetic."""

from collections.abc import Callable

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
    assert len(bench.evaluations()) == 2
    assert "prior evaluations on this holdout: 1" in (bench.run_dir / "report.md").read_text(
        "utf-8"
    )
