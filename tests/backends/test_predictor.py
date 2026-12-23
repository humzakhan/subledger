import json
import math
import sys

import duckdb
import numpy as np
import pytest
from conftest import LABELS, METHODS
from safetensors.numpy import load_file

from subledger.backends import load_predictor, read_dev_predictions
from subledger.backends.conformance import WORKER_GROUP
from subledger.backends.local_cpu.featurizer import apply_idf, hashed_vector
from subledger.backends.local_cpu.predictor import MODEL_FILES, load_model
from subledger.backends.local_cpu.train import TfidfParams, fit_tfidf
from subledger.core import ErrorCode, SubledgerError

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

TOLERANCE = 1e-6  # Q-009-3
DEV_INPUTS = {
    "CAFE ORCHID #103",
    "PAPERTRAIL SUPPLY 9004",
    "NIMBUS SOFTWARE SUB",
    "HARBOR UTILITIES 03",
}


def dev_inputs(bench) -> list[dict]:
    with duckdb.connect() as db:
        records = db.execute(
            "SELECT input_json FROM read_parquet(?) ORDER BY row_id",
            [str(bench.root / "inputs" / "dev.parquet")],
        ).fetchall()
    return [json.loads(record[0]) for record in records]


def test_req_009_15_predictor_needs_no_sklearn(bench, monkeypatch, sklearn_extra) -> None:
    """REQ-009-15: verify first, predict without sklearn, equal to `dev_predictions`."""
    dests = {method: bench.run(method)[1] for method in METHODS}
    for name in [n for n in sys.modules if n.split(".")[0] in ("sklearn", "scipy")]:
        monkeypatch.setitem(sys.modules, name, None)
    inputs = dev_inputs(bench)
    assert {row["description"] for row in inputs} == DEV_INPUTS
    for method, dest in dests.items():
        predictor = load_predictor(dest)
        outputs = predictor.predict(inputs)
        stored = read_dev_predictions(dest / "dev_predictions.parquet")
        assert [(o["label"], o["confidence"]) for o in outputs] == [
            (row.label, row.confidence) for row in stored
        ], method
        assert all(o["label"] in LABELS and 0.0 <= o["confidence"] <= 1.0 for o in outputs)
        target = dest / MODEL_FILES[method][0]
        target.write_bytes(target.read_bytes() + b" ")
        with pytest.raises(SubledgerError) as caught:
            load_predictor(dest)
        assert caught.value.code is ErrorCode.E_VALIDATION
        assert caught.value.message == "artifact_hash_mismatch"


def test_req_009_15_probabilities_match_after_reload(tmp_path, sklearn_extra) -> None:
    """REQ-009-15: the reloaded weights give sklearn's probabilities, also for two classes."""
    table = [
        ("cafe orchid coffee", "meals"),
        ("cafe lunch", "meals"),
        ("metro rail ticket", "travel"),
        ("metro taxi", "travel"),
        ("nimbus software", "software"),
        ("nimbus licence", "software"),
    ]
    texts = ["cafe orchid", "metro nimbus", "something else", ""]
    for name, classes in (("three", 3), ("two", 2)):
        out = tmp_path / name
        out.mkdir()
        rows = [({"d": text}, label) for text, label in table[: classes * 2]]
        fit = fit_tfidf(rows, ["d"], out, TfidfParams(), seed=7)
        model = load_model(out, "tfidf_logreg")
        for text in texts:
            vector = apply_idf(hashed_vector(text), fit.idf)
            dense = np.zeros((1, 1 << 16))
            dense[0, list(vector)] = list(vector.values())
            expected = fit.model.predict_proba(dense)[0]
            label, confidence = model.predict_one({"d": text})
            assert label == fit.model.classes_[expected.argmax()]
            assert math.isclose(confidence, expected.max(), abs_tol=TOLERANCE)
            if classes == 2:
                z = float(fit.model.coef_[0] @ dense[0] + fit.model.intercept_[0])
                sigmoid = 1 / (1 + math.exp(-z))
                assert math.isclose(confidence, max(sigmoid, 1 - sigmoid), abs_tol=TOLERANCE)
        if classes == 2:
            tensors = load_file(out / "weights.safetensors")
            assert not tensors["coef"][0].any()
            assert tensors["intercept"][0] == 0.0


def test_req_009_15_idf_train_only_and_missing_class(bench, sklearn_extra) -> None:
    """REQ-009-15: IDF from train rows only; an untrained label is never predicted."""
    _, dest, manifest = bench.run("tfidf_logreg")
    idf = load_file(dest / "weights.safetensors")["idf"]
    # `cafe` is in 3 of the 8 train rows (dev rows add a 4th); `harbor` is in dev only.
    (cafe,) = hashed_vector("cafe")
    (harbor,) = hashed_vector("harbor")
    assert math.isclose(idf[cafe], math.log(9 / 4) + 1, rel_tol=TOLERANCE)
    assert math.isclose(idf[harbor], math.log(9 / 1) + 1, rel_tol=TOLERANCE)

    featurizer = json.loads((dest / "featurizer.json").read_text())
    assert featurizer["classes"] == ["meals", "office_supplies", "software", "travel"]
    assert manifest.labels == LABELS
    predictor = load_predictor(dest)
    outputs = predictor.predict([*dev_inputs(bench), {"description": "utilities utilities"}])
    assert "utilities" not in {o["label"] for o in outputs}

    intercept = load_file(dest / "weights.safetensors")["intercept"].astype(np.float64)
    only = np.exp(intercept) / np.exp(intercept).sum()
    (empty,) = predictor.predict([{"description": ""}])
    assert empty["label"] == featurizer["classes"][only.argmax()]
    assert math.isclose(empty["confidence"], only.max(), abs_tol=TOLERANCE)


def test_req_009_28_confidence_in_unit_interval_and_labels_in_set(bench, sklearn_extra) -> None:
    """REQ-009-28: every predictor, any input: confidence in [0, 1] and a configured label."""
    inputs = [
        {},
        {"description": ""},
        {"description": None},
        {"description": 42},
        {"description": "never seen before"},
        {"description": "cafe " * 500},
    ]
    for method in METHODS:
        outputs = load_predictor(bench.run(method)[1]).predict(inputs)
        assert len(outputs) == len(inputs)
        for output in outputs:
            assert type(output["confidence"]) is float
            assert 0.0 <= output["confidence"] <= 1.0
            assert output["label"] in LABELS
