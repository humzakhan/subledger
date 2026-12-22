"""Metric tests. Golden values are copied from SPEC-007. All data is synthetic."""

from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path

import duckdb
import pytest

from subledger.backends.predictions import DevPrediction, write_dev_predictions
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.data.holdout import carve
from subledger.data.models import CarveRequest
from subledger.data.split import time_cutoffs
from subledger.scoring.metrics import (
    Scored,
    bootstrap_seed,
    count_unscored_classes,
    dev_metrics,
    increment,
    score_rung,
    wilson,
    with_macro_intervals,
)
from subledger.scoring.models import Report, ScoringFailure
from subledger.scoring.report import scorer_hash
from subledger.taskspec.models import SplitSpec
from tests.scoring.conftest import (
    DEFAULT_GATE,
    LABELS,
    TASK,
    Bench,
    payee_name,
    write_artifact,
)

TRUE = ["a", "a", "a", "a", "b", "b", "b", "c", "c", "c"]
PREDICTED: list[str | None] = ["a", "a", "a", "b", "b", "b", "c", "c", "c", "c"]


def test_req_007_06_worked_vector_and_rounding() -> None:
    """REQ-007-06: the scorer compares only the projected label, with exact counts."""
    truths = TRUE
    scored = Scored.at_threshold("tfidf_logreg", list(PREDICTED), [0.9] * 10, 0.5)
    row = score_rung(truths, scored, ["a", "b", "c"])

    # Per class: a tp 3, fn 1, fp 0; b tp 2, fn 1, fp 1; c tp 3, fn 0, fp 1.
    assert round(row.metrics["macro_f1"].value, 7) == 0.7936508
    assert abs(row.metrics["macro_f1"].value - 50 / 63) < 1e-12
    assert (row.metrics["macro_f1"].num, row.metrics["macro_f1"].den) == (50, 63)
    accuracy = row.metrics["accuracy"]
    assert (accuracy.num, accuracy.den, accuracy.value) == (8, 10, 0.8)

    # A wrong label, a missing label and a value outside the labels are each a miss. The
    # confidence is not compared, and the label field need not be called `label`.
    field = "category"
    rows = [{field: "a"}, {field: "b"}, {field: "c"}, {field: "a"}]
    predicted = ["b", None, "zzz", "a"]
    other = Scored.at_threshold("majority", predicted, [0.99, 0.01, 0.5, 0.2], 0.0)
    result = score_rung([r[field] for r in rows], other, ["a", "b", "c"])
    assert (result.metrics["accuracy"].num, result.metrics["accuracy"].den) == (1, 4)

    # macro_f1 averages the classes with support; the others are counted.
    only_a = score_rung(
        ["a", "a"], Scored.at_threshold("majority", ["a", "b"], [1, 1], 0.0), ["a", "b"]
    )
    macro = only_a.metrics["macro_f1"]
    assert (macro.num, macro.den) == (2, 3)  # 1/3 if the unsupported class were averaged in
    assert count_unscored_classes(["a", "a"], ["a", "b"]) == 1
    assert count_unscored_classes(truths, ["a", "b", "c", "d"]) == 1


def test_req_007_31_accuracy_at_frozen_threshold(tmp_path: Path) -> None:
    """REQ-007-31: dev metrics come from the artifact's frozen threshold and dev predictions."""
    artifact = tmp_path / "artifacts" / "tfidf_logreg"
    write_artifact(artifact, "tfidf_logreg", 0.6, LABELS)
    dev = tmp_path / "dev.parquet"
    truth = ["meals", "meals", "software", "travel", "meals"]
    with duckdb.connect() as db:
        db.execute("CREATE TABLE dev(row_id VARCHAR, label_json VARCHAR)")
        db.executemany(
            "INSERT INTO dev VALUES (?, ?)",
            [[f"r{i}", f'{{"category":"{label}"}}'] for i, label in enumerate(truth)],
        )
        db.execute(f"COPY dev TO '{dev}' (FORMAT parquet)")
    write_dev_predictions(
        artifact / "dev_predictions.parquet",
        [
            DevPrediction("r0", "meals", 0.9),
            DevPrediction("r1", "travel", 0.6),  # equal to the threshold: accepted, and wrong
            DevPrediction("r2", "software", 0.59),  # to review, though right
            DevPrediction("r3", "travel", 0.8),
            DevPrediction("r4", "travel", 0.5),  # to review and wrong: not an accepted error
        ],
    )

    result = dev_metrics("tfidf_logreg", artifact, dev)

    assert (result.n_dev, result.dev_correct, result.threshold) == (5, 3, 0.6)
    automation = result.automation
    assert (automation.n_accepted, automation.n_review, automation.accepted_errors) == (3, 2, 1)
    at_threshold = result.metrics["accuracy_at_coverage"]
    assert (at_threshold.num, at_threshold.den) == (2, 3)
    coverage = result.automation.achieved_coverage
    assert (coverage.num, coverage.den) == (3, 5)
    (artifact / "decision.json").write_text("{}", "utf-8")
    with pytest.raises(SubledgerError):
        dev_metrics("tfidf_logreg", artifact, dev)


def test_req_007_34_wilson_and_bootstrap_intervals() -> None:
    """REQ-007-34: Wilson intervals for proportions, a seeded unit bootstrap for macro_f1."""
    for (num, den), expected in (
        ((8, 10), (0.4901625, 0.9433178)),
        ((0, 10), (0.0, 0.2775328)),
        ((10, 10), (0.7224672, 1.0)),
    ):
        low, high = wilson(num, den)
        assert low == pytest.approx(expected[0], abs=1e-6)
        assert high == pytest.approx(expected[1], abs=1e-6)

    holdout_hash = "hh_synthetic"
    units = [f"u{i}" for i in range(10)]
    scored = Scored.at_threshold("tfidf_logreg", list(PREDICTED), [0.9] * 10, 0.5)
    table = [score_rung(TRUE, scored, ["a", "b", "c"])]

    def run() -> tuple[float | None, float | None]:
        rows = with_macro_intervals(
            table,
            TRUE,
            [scored.predicted],
            ["a", "b", "c"],
            units,
            bootstrap_seed(holdout_hash),
        )
        metric = rows[0].metrics["macro_f1"]
        return metric.lower, metric.upper

    low, high = run()
    assert low is not None
    assert high is not None
    assert 0.0 <= low <= 50 / 63 <= high <= 1.0
    assert run() == (low, high)  # seeded from the holdout hash, not the global state
    assert bootstrap_seed(holdout_hash) != bootstrap_seed("hh_other")


def test_req_007_40_unit_bootstrap_and_insufficient_evidence(
    make_bench: Callable[..., Bench], tmp_path: Path
) -> None:
    """REQ-007-40: sample by payee unit; no interval and no evidence below `min_units`."""
    scored = Scored.at_threshold("tfidf_logreg", list(PREDICTED), [0.9] * 10, 0.5)
    lookup = Scored.at_threshold("payee_lookup", [*TRUE], [0.9] * 10, 0.5)
    repeat = [True] * 10

    # Tiny sample: two units, below min_units.
    units = ["u1"] * 5 + ["u2"] * 5
    small = increment(TRUE, scored, lookup, units, repeat, seed=1, min_units=20)
    assert (small.sufficient, small.by_novelty) == (False, None)
    assert (small.accepted_errors_per_100.lower, small.accepted_errors_per_100.upper) == (
        None,
        None,
    )

    # One dominant payee: whole units are resampled, not rows, so the interval differs.
    dominant = ["big"] * 8 + ["x", "y"]
    wide = increment(TRUE, scored, lookup, dominant, repeat, seed=1, min_units=3)
    spread = increment(
        TRUE, scored, lookup, [f"u{i}" for i in range(10)], repeat, seed=1, min_units=3
    )
    assert wide.sufficient
    assert wide.accepted_errors_per_100.lower is not None
    assert wide.accepted_errors_per_100 != spread.accepted_errors_per_100

    # Date ties: each cutoff is a date, so rows of one date stay on one side of it.
    days = ["2026-01-01"] * 10 + ["2026-01-02"] * 6 + ["2026-01-03"] * 4
    split = SplitSpec(method="time", train=70, dev=15, holdout=15, time_field="date")
    assert time_cutoffs(days, split) == ("2026-01-03", "2026-01-02")

    # A holdout with one supported class is refused before lock (REQ-006-16).
    bench = make_bench(lock=False)
    source = tmp_path / "synthetic.csv"
    lines = ["date,description,category"]
    for i in range(200):
        label = "meals" if i >= 170 else LABELS[i % 3]
        day = date(2026, 1, 1) + timedelta(days=i)
        lines.append(f"{day.isoformat()},{payee_name(i)},{label}")
    source.write_text("\n".join(lines) + "\n", "utf-8")
    bench.set_gate({**DEFAULT_GATE, "min_holdout_rows": 10, "min_units": 2})
    with pytest.raises(SubledgerError) as refused:
        carve(
            bench.project,
            CarveRequest(task=TASK, file=source, provenance="synthetic"),
            scorer_hash=scorer_hash(),
        )
    assert refused.value.code is ErrorCode.E_HOLDOUT_TOO_SMALL
    assert "class_support_holdout" in refused.value.message
    assert not bench.project.protected().holdout_state(TASK).locked

    # Through `eval.run`: the report names the unit, and too few units fail the gate.
    few = make_bench(gate={**DEFAULT_GATE, "min_units": 41})
    with pytest.raises(ScoringFailure) as failed:
        few.evaluate()
    report = failed.value.data
    assert isinstance(report, Report)
    assert (report.sampling_unit, report.n_units) == ("payee_key", 40)
    assert [reason.code for reason in report.gate.reasons] == ["evidence_insufficient"]
    assert report.candidate.metrics["macro_f1"].lower is None
    assert report.increment.reviews_saved_per_100.lower is None
