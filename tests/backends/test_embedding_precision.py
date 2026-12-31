"""Half-precision encoder check with a tiny synthetic checkpoint and no GPU."""

import importlib
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from subledger.backends import read_dev_predictions
from subledger.backends.torch_common import embedding, worker
from subledger.backends.torch_common.method import read_config
from subledger.backends.torch_common.params import load_settings
from subledger.backends.torch_common.weights import ModelSource
from subledger.core import canonical_json
from subledger.testing.splits import write_split_pair
from tests.backends.test_torch_common import EMBEDDING, job_spec, require_extra, tiny_models

_LARGE = "qwen3-embedding-4b"


def _synthetic_challenger(registry: Path, cache: Path) -> str:
    document = json.loads(registry.read_bytes())
    small = next(item for item in document["models"] if item["id"] == EMBEDDING)
    revision = str(small["revision"])
    shutil.copytree(cache / EMBEDDING / revision, cache / _LARGE / revision)
    document["models"].append(
        small
        | {
            "id": _LARGE,
            "source": f"hf:synthetic/{_LARGE}",
            "memory_mb": {"fp16": 6, "fp32": 12},
        }
    )
    registry.write_bytes(canonical_json(document))
    return revision


def test_req_009_53_loads_and_sizes_saved_half_precision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Size and load the encoder in its saved dtype, with float32 output vectors."""
    require_extra()
    torch = importlib.import_module("torch")
    transformers = importlib.import_module("transformers")
    np = importlib.import_module("numpy")
    registry, cache = tiny_models(tmp_path)
    revision = _synthetic_challenger(registry, cache)
    source = ModelSource(registry, cache)
    weights = source.verified(source.entry(_LARGE))
    write_split_pair(tmp_path / "inputs")
    spec = job_spec(tmp_path, method="embedding_head", base_model=EMBEDDING)
    half = spec.model_copy(update={
        "base_model": _LARGE,
        "params": spec.params | {"encoder_dtype": "float16", "encoder_revision": revision},
    })  # fmt: skip
    settings = load_settings(half)

    entry = weights.entry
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
    runner = worker._Runner(method, source, "cpu")  # pyright: ignore[reportPrivateUsage]
    moved = half.model_copy(update={"params": half.params | {"encoder_revision": "f" * 40}})
    refused = worker._train(tmp_path, moved, tmp_path, runner)  # pyright: ignore[reportPrivateUsage]
    assert (refused.state, refused.message) == ("failed", "encoder_revision_mismatch")
    out = tmp_path / half.output_dir
    assert not out.exists()
    assert not loaded

    done = worker._train(tmp_path, half, tmp_path, runner)  # pyright: ignore[reportPrivateUsage]
    assert done.state == "succeeded"
    assert loaded == [(torch.float16, torch.float16)] * 2
    assert len(read_dev_predictions(out / "dev_predictions.parquet")) == 4
    config = read_config(out)
    assert config.base_model == _LARGE
    assert config.dtype == "float16"
    assert config.revision == weights.entry.revision
    classifier = embedding._HeadClassifier(out, config, weights, "cpu")  # pyright: ignore[reportPrivateUsage]
    vectors = classifier.encode_texts(["Synthetic example"])
    assert loaded[-1] == (torch.float16, torch.float16)
    assert vectors.dtype == np.float32
    assert np.isfinite(vectors).all()
    assert len(classifier.classify([{"description": "Synthetic example"}])) == 1
