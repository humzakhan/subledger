"""The `encoder_finetune` GPU conformance and memory test (SPEC-017 1.4, REQ-017-20).

Marked `gpu`: it needs a CUDA card and the fetched `modernbert-base` weights, so it is skipped
without them. It follows `test_local_cuda.py::test_req_009_34_lora_smoke`.
"""

import gc
import importlib
import json
from pathlib import Path

import pytest

from subledger.backends import load_predictor, read_dev_predictions
from subledger.backends.local_cuda import LocalCudaBackend
from tests.backends.test_local_cuda import (
    _REAL_CACHE,
    LABELS,
    _peak_vram_mb,
    _require_real_models,
    _write_rows,
)
from tests.backends.test_torch_common import job_spec, run_job, use_offline_worker

_MODEL = "modernbert-base"


@pytest.mark.gpu
def test_req_017_20_conformance_and_memory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-017-20: `encoder_finetune` MUST train `modernbert-base` within 12 GB VRAM, load its
    weights the strict way (REQ-009-35) and predict only configured labels, and the registered
    predictor MUST give the answers the worker recorded within 0.001."""
    _require_real_models(_MODEL)
    root = tmp_path / "project"
    # A long memo, so every row fills the default `max_length` of 256 tokens.
    _write_rows(root, n_train=40, n_dev=10, memo=" invented memo line" * 80)
    use_offline_worker(monkeypatch, device="cuda")
    backend = LocalCudaBackend(root, cache_dir=_REAL_CACHE)
    spec = job_spec(root, method="encoder_finetune", base_model=_MODEL, params={"min_steps": 50})
    dest = root / "artifacts"

    manifest, log = run_job(backend, spec, dest, timeout_s=1800)

    assert {entry.path for entry in manifest.files} == {
        "weights.safetensors",
        "model.json",
        "dev_predictions.parquet",
        "decision.json",
    }
    predictions = read_dev_predictions(dest / "dev_predictions.parquet")
    assert len(predictions) == 10
    assert {prediction.label for prediction in predictions} <= set(LABELS)
    peak = _peak_vram_mb(log)
    assert 0 < peak <= 12 * 1024

    # The registered predictor, in this process, gives the answers the worker recorded.
    monkeypatch.setenv("SUBLEDGER_MODEL_CACHE", str(_REAL_CACHE))
    parquet = importlib.import_module("pyarrow.parquet")
    dev = parquet.read_table(root / "inputs" / "dev.parquet", columns=["input_json"])
    predictor = load_predictor(dest)
    found = predictor.predict([json.loads(row) for row in dev.column("input_json").to_pylist()])
    del predictor
    gc.collect()
    importlib.import_module("torch").cuda.empty_cache()
    assert [result["label"] for result in found] == [p.label for p in predictions]
    gap = max(
        abs(float(str(result["confidence"])) - p.confidence)
        for result, p in zip(found, predictions, strict=True)
    )
    assert gap <= 0.001
