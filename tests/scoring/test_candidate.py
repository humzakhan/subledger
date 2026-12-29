"""The report candidate is the rung the run serves. All data is synthetic."""

from collections.abc import Callable

from subledger.core.ids import canonical_json, sha256_file
from subledger.scoring.models import CANDIDATE, COMPARATORS, Report
from tests.scoring.conftest import LABELS, Bench, Stub, right_first, write_artifact


def _serving(bench: Bench, rung: str) -> None:
    """Add a rung that is not one of the fixed four: the run serves it."""
    directory = bench.run_dir / "artifacts" / rung
    manifest = write_artifact(directory, rung, 0.75, LABELS, dataset_hash=bench.dataset_hash)
    guess = right_first(114)
    bench.predictors[rung] = Stub(
        manifest,
        {
            canonical_json(r.input): guess(i, str(r.label["category"]))
            for i, r in enumerate(bench.rows)
        },
    )


def _check(bench: Bench, rung: str, threshold: float) -> Report:
    report = bench.evaluate().data
    assert report is not None
    assert (report.candidate.rung, report.gate_inputs.candidate) == (rung, rung)
    assert [row.rung for row in report.baselines] == list(COMPARATORS)
    assert report.gate_inputs.comparators == list(COMPARATORS)
    assert report.candidate.automation.threshold == threshold
    assert report.lineage.method == rung
    manifest = bench.run_dir / "artifacts" / rung / "manifest.json"
    assert report.lineage.artifact_manifest_sha256 == sha256_file(manifest)
    return report


def test_req_007_42_candidate_is_serving_rung(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-42: the report candidate MUST be the `serving_rung` recorded in the run config (any
    implemented rung, `tfidf_logreg` by default), scored through its registered predictor with its
    dev threshold against the same three comparators."""
    _check(make_bench(), CANDIDATE, 0.5)

    other = make_bench(serving="embedding_knn")
    _serving(other, "embedding_knn")
    report = _check(other, "embedding_knn", 0.75)
    assert report.candidate.metrics["accuracy"].num == 114

    comparator = make_bench(serving="payee_lookup", guesses={"payee_lookup": right_first(110)})
    assert _check(comparator, "payee_lookup", 0.5).candidate.metrics["accuracy"].num == 110
