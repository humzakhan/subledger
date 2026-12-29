"""The `blend` artifact on SYNTHETIC data. No torch."""

import json
import shutil
import sys
from pathlib import Path

import pytest

from subledger.backends import JobSpec, load_backend
from subledger.backends.base import MANIFEST_FILE, verify_manifest, wait_for_job
from subledger.backends.blend import BLEND, BLEND_SECOND, build_blend, combine
from subledger.backends.conformance import WORKER_GROUP
from subledger.backends.lookup_first import LOOKUP_FIRST, build_lookup_first
from subledger.backends.predictions import DEV_PREDICTIONS_FILE, read_dev_predictions
from subledger.backends.registry import load_predictor
from subledger.backends.rows import read_rows
from subledger.core import ErrorCode, SubledgerError
from subledger.core.ids import canonical_json, sha256_bytes, sha256_file
from tests.backends.conftest import LABELS, Bench
from tests.scoring.conftest import write_artifact

if sys.platform == "win32":
    import _winapi


def test_req_017_31_blend_table() -> None:
    """REQ-017-31: the weighted score of each chosen label; the higher one is the confidence."""
    table = (
        (("travel", 0.8), ("travel", 0.6), ("travel", 0.7)),
        (("travel", 0.8), ("meals", 0.6), ("travel", 0.4)),
        (("travel", 0.5), ("meals", 0.9), ("meals", 0.45)),
    )
    for first, second, (label, confidence) in table:
        assert combine(first, second, 50) == (label, pytest.approx(confidence))
        assert combine(first, second, 100) == first
        assert combine(first, second, 0) == second
    # A tie goes to the first model, and at a weight of 0 to the second, even at confidence 0.
    assert combine(("travel", 0.6), ("meals", 0.6), 50)[0] == "travel"
    assert combine(("travel", 0.0), ("meals", 0.0), 0) == ("meals", 0.0)
    assert combine(("travel", 0.0), ("meals", 0.0), 100) == ("travel", 0.0)


def _train(bench: Bench, spec: JobSpec, folder: str) -> Path:
    """One real `local-cpu` job, fetched into `artifacts/<folder>`."""
    backend = load_backend("local-cpu", project_root=bench.root)
    handle = backend.submit(spec)
    status = wait_for_job(backend, handle, timeout_s=120, poll_s=0.05)
    assert status.state == "succeeded", status.message
    dest = bench.root / "artifacts" / folder
    backend.fetch_artifacts(handle, dest)
    return dest


@pytest.mark.xdist_group(WORKER_GROUP)
def test_lookup_first_over_a_blend(bench: Bench, sklearn_extra: None) -> None:
    """The lookup on top of a blend serves on the dev rows what the dev predictions say."""
    for method in ("payee_lookup", "tfidf_logreg"):
        _train(bench, bench.spec(method), method)
    spec = bench.spec("tfidf_logreg")
    other = {"params": {**spec.params, "c_milli": 20}, "output_dir": f"work/{BLEND_SECOND}"}
    _train(bench, spec.model_copy(update=other), BLEND_SECOND)

    artifacts, dev_path = bench.root / "artifacts", bench.root / "inputs" / "dev.parquet"
    build_blend(
        artifacts,
        "tfidf_logreg",
        BLEND_SECOND,
        first_percent=60,
        dev_path=dev_path,
        max_accepted_error="0.1",
    )
    build_lookup_first(artifacts, BLEND, dev_path=dev_path, max_accepted_error="0.1")

    first, second, blended, served = (
        {p.row_id: p for p in read_dev_predictions(artifacts / name / DEV_PREDICTIONS_FILE)}
        for name in ("tfidf_logreg", BLEND_SECOND, BLEND, LOOKUP_FIRST)
    )
    assert first != second
    for row_id, answer in blended.items():
        a, b = first[row_id], second[row_id]
        expected = combine((a.label, a.confidence), (b.label, b.confidence), 60)
        assert (answer.label, answer.confidence) == expected

    rows = read_rows(dev_path, "category", LABELS)
    for name, stored in ((BLEND, blended), (LOOKUP_FIRST, served)):
        outputs = load_predictor(artifacts / name).predict([row.inputs for row in rows])
        for row, output in zip(rows, outputs, strict=True):
            assert output["label"] == stored[row.row_id].label
            assert output["confidence"] == pytest.approx(stored[row.row_id].confidence)
    assert any(served[row_id] == blended[row_id] for row_id in served)  # the blend answers some

    # `verify_manifest` alone reaches a trained file two levels down, before anything loads.
    verify_manifest(artifacts / LOOKUP_FIRST)
    nested = verify_manifest(artifacts / BLEND_SECOND)
    [trained, *_] = [e.path for e in nested.files if e.path.endswith(".safetensors")]
    target = artifacts / BLEND_SECOND / trained
    original = target.read_bytes()
    target.write_bytes(original + b"\n")
    for name in (BLEND, LOOKUP_FIRST):
        with pytest.raises(SubledgerError) as refused:
            verify_manifest(artifacts / name)
        assert refused.value.message == "artifact_hash_mismatch"
    target.write_bytes(original)

    manifest = artifacts / BLEND_SECOND / MANIFEST_FILE
    manifest.write_bytes(manifest.read_bytes() + b"\n")
    for name in (BLEND, LOOKUP_FIRST):
        with pytest.raises(SubledgerError) as refused:
            load_predictor(artifacts / name)
        assert refused.value.code is ErrorCode.E_VALIDATION


def _joined(root: Path) -> tuple[Path, Path]:
    """A `lookup-first` artifact and the sibling that its `members.json` names. SYNTHETIC."""
    served, sibling = root / "lookup_first", root / "model"
    write_artifact(sibling, "majority", 0.5, LABELS)
    write_artifact(served, "lookup_first", 0.5, LABELS)
    named = {"model": {"rung": "model", "manifest_sha256": sha256_file(sibling / MANIFEST_FILE)}}
    content = canonical_json(named)
    (served / "members.json").write_bytes(content)
    path = served / MANIFEST_FILE
    manifest = json.loads(path.read_bytes())
    listed = {"path": "members.json", "sha256": sha256_bytes(content), "bytes": len(content)}
    manifest["files"].append(listed)
    path.write_text(json.dumps({**manifest, "predictor": "lookup-first"}), "utf-8")
    return served, sibling


@pytest.mark.parametrize("fault", ["changed", "missing", "linked"])
def test_req_009_15_a_joined_artifact_checks_its_siblings(tmp_path: Path, fault: str) -> None:
    """REQ-009-15: `verify_manifest` refuses a joined artifact whose sibling has another
    manifest, is gone, or is reached through a junction or a link."""
    served, sibling = _joined(tmp_path)
    verify_manifest(served)
    if fault == "changed":  # still a valid manifest: only its hash differs
        manifest = sibling / MANIFEST_FILE
        manifest.write_bytes(manifest.read_bytes() + b"\n")
        verify_manifest(sibling)
    elif fault == "missing":
        shutil.rmtree(sibling)
    else:
        moved = tmp_path / "moved"
        sibling.rename(moved)
        try:
            if sys.platform == "win32":
                _winapi.CreateJunction(str(moved), str(sibling))
            else:
                sibling.symlink_to(moved, target_is_directory=True)
        except OSError:
            pytest.skip("the operating system refuses to make a link here")

    with pytest.raises(SubledgerError, match="artifact_hash_mismatch"):
        verify_manifest(served)
