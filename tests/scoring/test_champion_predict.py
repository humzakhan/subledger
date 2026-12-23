"""`predict run` without `--run` serves the verified champion. All data is synthetic."""

import json
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

import pytest
from pydantic import JsonValue

from subledger.api import predict as predict_module
from subledger.api.models import PredictSummary
from subledger.backends.base import MANIFEST_FILE, ArtifactManifest, verify_manifest
from subledger.core.errors import ErrorCode, OpFailure, SubledgerError
from subledger.core.ids import sha256_file
from subledger.scoring import receipt
from subledger.scoring.models import ScoringFailure
from subledger.scoring.promote import promote
from subledger.taskspec.models import TaskSpec
from tests.scoring.conftest import TASK, Bench, FakeTty, Stub, right_first


def _check_tampering_refused(run_dir: Path, refusal: Callable[[], ErrorCode]) -> None:
    """An edited report or a swapped artifact stops champion serving."""
    report = run_dir / "report.json"
    written = report.read_bytes()
    report.write_bytes(written + b"\n")
    assert refusal() is ErrorCode.E_APPROVAL_REQUIRED
    report.write_bytes(written)

    # A swapped artifact with a matching manifest passes the manifest check, not the receipt.
    directory = run_dir / "artifacts" / "tfidf_logreg"
    decision, manifest = directory / "decision.json", directory / MANIFEST_FILE
    scored = decision.read_bytes(), manifest.read_bytes()
    decision.write_bytes(scored[0].replace(b"0.5", b"0.1"))
    listed = ArtifactManifest.model_validate_json(scored[1])
    files = [
        entry.model_copy(update={"sha256": sha256_file(decision)})
        if entry.path == decision.name
        else entry
        for entry in listed.files
    ]
    manifest.write_text(listed.model_copy(update={"files": files}).model_dump_json(), "utf-8")
    verify_manifest(directory)
    assert refusal() is ErrorCode.E_APPROVAL_REQUIRED

    manifest.write_bytes(scored[1])  # only the decision differs from the manifest now
    assert refusal() is ErrorCode.E_VALIDATION


def test_req_007_45_predict_uses_verified_champion(
    make_bench: Callable[..., Bench], monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-007-45: `predict run` without `--run` MUST use the champion, MUST verify the receipt of
    REQ-007-39 first, MUST return `E_CHAMPION_NOT_FOUND` when there is none, and MUST send every
    output that fails a check or falls below the threshold to review."""
    bench = make_bench(provenance="real", carved=True, guesses={"tfidf_logreg": right_first(108)})
    loaded: list[str] = []
    failing: set[int] = set()

    def load(directory: Path) -> Stub:
        loaded.append(directory.parent.parent.name)
        return bench.predictors[directory.name]

    def checks(_task: TaskSpec, outputs: Sequence[Mapping[str, JsonValue]]) -> list[bool]:
        return [i not in failing for i in range(len(outputs))]

    monkeypatch.setattr(predict_module, "load_predictor", load)
    monkeypatch.setattr(predict_module, "run_default_checks", checks)
    rows = [bench.rows[0].input, bench.rows[1].input]

    def predict() -> object:
        request = predict_module.PredictRequest(
            task=TASK, project=bench.project.root, input=json.dumps(rows)
        )
        return predict_module.run_predict(request).data

    def refusal() -> ErrorCode:
        with pytest.raises(SubledgerError) as refused:
            predict()
        return refused.value.code

    assert refusal() is ErrorCode.E_CHAMPION_NOT_FOUND
    bench.evaluate()
    assert refusal() is ErrorCode.E_CHAMPION_NOT_FOUND  # evaluated, not promoted
    promote(bench.project, TASK, bench.run_id, tty=FakeTty(f"promote {bench.run_id}\n"))
    assert loaded == []

    data = predict()
    assert isinstance(data, PredictSummary)
    assert (data.run_id, data.rung, data.n_needs_review) == (bench.run_id, "tfidf_logreg", 0)
    assert loaded == [bench.run_id]

    failing.add(1)
    with pytest.raises(OpFailure) as flagged:
        predict()
    assert flagged.value.errors[0].code is ErrorCode.E_NEEDS_REVIEW
    assert isinstance(flagged.value.data, PredictSummary)
    assert flagged.value.data.n_needs_review == 1

    failing.clear()
    # A scorer upgrade does not stop serving. Promoting again needs a report under the new scorer.
    monkeypatch.setattr(receipt, "scorer_hash", lambda: "upgraded")
    after_upgrade = predict()
    assert isinstance(after_upgrade, PredictSummary)
    assert after_upgrade.run_id == bench.run_id
    with pytest.raises(ScoringFailure) as stale_scorer:
        promote(bench.project, TASK, bench.run_id, tty=FakeTty(f"promote {bench.run_id}\n"))
    assert stale_scorer.value.errors[0].code is ErrorCode.E_APPROVAL_REQUIRED

    loaded.clear()
    _check_tampering_refused(bench.run_dir, refusal)
    assert loaded == []
