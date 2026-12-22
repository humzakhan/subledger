"""Gate tests. The outcomes are fixed by SPEC-007 section 1.4. All data is synthetic."""

from collections.abc import Callable

import pytest

from subledger.core.exitcodes import exit_code_for
from subledger.scoring.gate import replay_gate
from subledger.scoring.metrics import Scored, score_rung
from subledger.scoring.models import GateInputs, Report, RungRow, ScoringFailure
from tests.scoring.conftest import Bench, right_first

COMPARATORS = ["majority", "keyword_rules", "payee_lookup"]


def _row(rung: str, correct: int) -> RungRow:
    """A rung that is right on `correct` of 100 rows and accepts all of them."""
    predicted: list[str | None] = [*["a"] * correct, *["b"] * (100 - correct)]
    scored = Scored.at_threshold(rung, predicted, [0.9] * 100, 0.5)
    return score_rung(["a"] * 100, scored, ["a", "b"])


def _inputs() -> GateInputs:
    return GateInputs(
        primary="accuracy",
        floors={"accuracy_at_coverage": 0.5},
        baseline_margin=0.0,
        coverage=0.5,
        max_accepted_error=0.1,
        min_holdout_rows=100,
        min_units=20,
        candidate="tfidf_logreg",
        comparators=list(COMPARATORS),
    )


def _verdict(candidate: RungRow, comparators: list[RungRow]) -> list[str]:
    result = replay_gate(_inputs(), candidate, comparators, 100, 40)
    assert result.passed == (not result.reasons)
    return [reason.code for reason in result.reasons]


def test_req_007_12_gate_rules(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-12: predetermined pass, loss, tie and missing-comparator cases."""
    candidate = _row("tfidf_logreg", 90)
    others = [_row("majority", 60), _row("keyword_rules", 70), _row("payee_lookup", 60)]
    assert _verdict(candidate, others) == []

    loss = _row("tfidf_logreg", 65)
    assert _verdict(loss, others) == ["not_above_baseline"]

    # An exact tie: the candidate's lower bound equals the best comparator's value.
    accuracy = candidate.metrics["accuracy"].model_copy(update={"lower": 0.7, "value": 0.8})
    tie = candidate.model_copy(update={"metrics": candidate.metrics | {"accuracy": accuracy}})
    assert _verdict(tie, others) == []

    # Floors are judged on the lower bound, not on the value (section 1.4).
    weak = [_row(name, 30) for name in COMPARATORS]
    assert _verdict(_row("tfidf_logreg", 45), weak) == ["below_floor"]
    straddling = _row("tfidf_logreg", 55)
    floored = straddling.metrics["accuracy_at_coverage"]
    assert floored.lower is not None
    assert floored.lower < 0.5 < floored.value
    [reason] = replay_gate(_inputs(), straddling, weak, 100, 40).reasons
    assert (reason.code, reason.metric) == ("below_floor", "accuracy_at_coverage")
    assert reason.observed == floored.lower

    assert _verdict(candidate, others[:2]) == ["comparator_missing"]
    no_metric = candidate.model_copy(
        update={"metrics": {"accuracy_at_coverage": candidate.metrics["accuracy_at_coverage"]}}
    )
    assert _verdict(no_metric, others) == ["metric_missing"]
    small = replay_gate(_inputs(), candidate, others, 99, 40)
    assert [reason.code for reason in small.reasons] == ["holdout_too_small"]

    # A failed gate fails `eval.run` with exit 4 and keeps the report.
    bench = make_bench(guesses={"tfidf_logreg": right_first(30)})
    with pytest.raises(ScoringFailure) as failed:
        bench.evaluate()
    assert [error.code.value for error in failed.value.errors] == ["E_GATE_FAILED"]
    assert exit_code_for(failed.value.errors) == 4
    assert isinstance(failed.value.data, Report)
    assert not failed.value.data.gate.passed


def test_req_007_36_replay_gate_pure_and_excludes_candidate(
    make_bench: Callable[..., Bench],
) -> None:
    """REQ-007-36: the report alone gives the verdict; the candidate is never a comparator."""
    report = make_bench().evaluate().data
    assert report is not None
    again = replay_gate(
        report.gate_inputs, report.candidate, report.baselines, report.n_holdout, report.n_units
    )
    assert again == report.gate
    assert report.candidate.rung not in report.gate_inputs.comparators

    # The candidate among the comparator rows changes nothing, even when it is the best.
    candidate = _row("tfidf_logreg", 90)
    others = [_row(name, 60) for name in COMPARATORS]
    inflated = _row("tfidf_logreg", 100)
    with_self = replay_gate(_inputs(), candidate, [*others, inflated], 100, 40)
    assert with_self == replay_gate(_inputs(), candidate, others, 100, 40)
    assert with_self.passed
