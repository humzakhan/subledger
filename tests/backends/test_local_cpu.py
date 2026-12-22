import json
import socket
import sys

import pytest
from conftest import METHODS

from subledger.backends import load_backend, read_dev_predictions, verify_manifest
from subledger.core import ErrorCode, SubledgerError

MODEL_FILES = {
    "majority": {"majority.json"},
    "keyword_rules": {"rules.json"},
    "payee_lookup": {"payee.json"},
    "tfidf_logreg": {"weights.safetensors", "featurizer.json"},
}
COMMON_FILES = {"decision.json", "dev_predictions.parquet"}


def test_req_009_07_capabilities(bench, monkeypatch) -> None:
    """REQ-009-07: local, offline, four methods; no sklearn gives the install hint."""
    backend = load_backend("local-cpu", project_root=bench.root)
    capabilities = backend.capabilities()
    assert capabilities.data_leaves_machine is False
    assert capabilities.requires_network is False
    assert capabilities.methods == list(METHODS)
    assert capabilities.hardware == ["cpu"]
    assert capabilities.max_params <= 9_000_000_000
    for name in [n for n in sys.modules if n.split(".")[0] == "sklearn"] or ["sklearn"]:
        monkeypatch.setitem(sys.modules, name, None)
    with pytest.raises(SubledgerError) as caught:
        backend.submit(bench.spec("tfidf_logreg"))
    assert caught.value.code is ErrorCode.E_BACKEND_UNAVAILABLE
    assert caught.value.hint == 'pip install "subledger[train]"'


@pytest.mark.slow
def test_req_009_10_trains_and_produces_artifacts(bench, sklearn_extra) -> None:
    """REQ-009-10: all four methods succeed and give exactly the section 1.3 files."""
    for method in METHODS:
        _, dest, manifest = bench.run(method)
        expected = MODEL_FILES[method] | COMMON_FILES
        assert {path.name for path in dest.iterdir()} == expected | {"manifest.json"}
        assert {entry.path for entry in manifest.files} == expected
        assert verify_manifest(dest) == manifest
        predictions = read_dev_predictions(dest / "dev_predictions.parquet")
        assert len({row.row_id for row in predictions}) == len(predictions) == 4
        assert all(0.0 <= row.confidence <= 1.0 for row in predictions)


def test_req_009_12_deterministic_training(new_bench, sklearn_extra) -> None:
    """REQ-009-12: identical JobSpec and data give identical predictions and manifest."""
    first, second = new_bench("first"), new_bench("second")
    for method in METHODS:
        assert first.spec(method) == second.spec(method)
        _, one, _ = first.run(method)
        _, two, _ = second.run(method)
        rows = [
            [
                (row.row_id, row.label, round(row.confidence, 12))
                for row in read_dev_predictions(dest / "dev_predictions.parquet")
            ]
            for dest in (one, two)
        ]
        assert rows[0] == rows[1]
        assert (one / "manifest.json").read_bytes() == (two / "manifest.json").read_bytes()


def test_req_009_13_no_pickle_in_artifacts(bench, sklearn_extra) -> None:
    """REQ-009-13: no pickle, joblib or npy; `featurizer.json` is plain JSON."""
    for method in METHODS:
        bench.run(method)
    suffixes = {path.suffix for path in bench.root.rglob("*") if path.is_file()}
    assert not suffixes & {".pkl", ".pickle", ".joblib", ".npy"}
    featurizer = bench.root / "artifacts" / "tfidf_logreg" / "featurizer.json"
    assert set(json.loads(featurizer.read_text())) == {
        "n_features_log2",
        "ngram_max",
        "text_fields",
        "classes",
    }


def test_req_009_19_works_offline(bench, monkeypatch, sklearn_extra) -> None:
    """REQ-009-19: every job succeeds with `socket.socket` replaced by a function that raises."""

    def refuse(*args: object, **kwargs: object) -> None:
        msg = "network use"
        raise AssertionError(msg)

    monkeypatch.setattr(socket, "socket", refuse)
    for method in METHODS:
        bench.run(method)
