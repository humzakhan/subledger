"""Half-precision encoder check with a tiny synthetic checkpoint and no GPU."""

import importlib
from pathlib import Path
from typing import Any

import pytest

from subledger.backends.rows import read_rows
from subledger.backends.torch_common import embedding, worker
from subledger.backends.torch_common.method import TrainJob, read_config
from subledger.backends.torch_common.params import load_settings
from subledger.backends.torch_common.weights import ModelSource
from subledger.testing.splits import write_split_pair
from tests.backends.test_torch_common import EMBEDDING, LABELS, job_spec, require_extra, tiny_models


def test_req_009_53_loads_and_sizes_saved_half_precision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Size and load the encoder in its saved dtype, with float32 output vectors."""
    require_extra()
    torch = importlib.import_module("torch")
    transformers = importlib.import_module("transformers")
    np = importlib.import_module("numpy")
    registry, cache = tiny_models(tmp_path)
    source = ModelSource(registry, cache)
    weights = source.verified(source.entry(EMBEDDING))
    write_split_pair(tmp_path / "inputs")
    spec = job_spec(tmp_path, method="embedding_head", base_model=EMBEDDING)
    half = spec.model_copy(update={"params": spec.params | {"encoder_dtype": "float16"}})
    settings = load_settings(half)

    entry = weights.entry.model_copy(update={"memory_mb": {"fp16": 6, "fp32": 12}})
    monkeypatch.setattr(worker, "limit_vram", lambda: 8 * 2**20)
    monkeypatch.setattr(worker, "compute_dtype", lambda device: "bfloat16")
    method = embedding.EMBEDDING_HEAD
    assert worker._fits(entry, method, "cuda", tmp_path, settings)  # pyright: ignore[reportPrivateUsage]
    assert not worker._fits(entry, method, "cuda", tmp_path, load_settings(spec))  # pyright: ignore[reportPrivateUsage]

    loaded: list[tuple[object, object]] = []
    from_pretrained = transformers.AutoModel.from_pretrained

    def from_local(directory: Path, **kwargs: Any) -> Any:
        assert kwargs["local_files_only"]
        assert not kwargs["trust_remote_code"]
        model = from_pretrained(directory, **kwargs)
        loaded.append((kwargs["dtype"], next(model.parameters()).dtype))
        return model

    monkeypatch.setattr(transformers.AutoModel, "from_pretrained", from_local)
    train = read_rows(tmp_path / spec.train_path, "category", LABELS)
    job = TrainJob(settings, weights, train, tmp_path, "cpu", 7, lambda line: None)
    method.train(job)
    config = read_config(tmp_path)
    assert config.dtype == "float16"
    assert config.revision == weights.entry.revision
    classifier = embedding._HeadClassifier(tmp_path, config, weights, "cpu")  # pyright: ignore[reportPrivateUsage]
    vectors = classifier.encode_texts(["Synthetic example"])
    assert loaded == [(torch.float16, torch.float16)] * 2
    assert vectors.dtype == np.float32
    assert np.isfinite(vectors).all()
    assert len(classifier.classify([{"description": "Synthetic example"}])) == 1
