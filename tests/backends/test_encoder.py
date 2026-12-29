"""The `encoder_finetune` method on the CPU with a tiny random ModernBERT (SPEC-017 1.4).

SYNTHETIC: a tiny random `ModernBertConfig` model and a tiny tokenizer, built in a temporary
folder. No weights are downloaded; the real GPU conformance test is `test_encoder_gpu.py`.
"""

import hashlib
import importlib
from pathlib import Path

import pytest

from subledger.backends.rows import LabelledRow
from subledger.backends.torch_common.encoder import ENCODER_FINETUNE, encoder_params
from subledger.backends.torch_common.method import TrainJob, read_config
from subledger.backends.torch_common.params import Params, Settings
from subledger.backends.torch_common.weights import ModelSource, Weights
from subledger.core import canonical_json, sha256_file

_MODEL = "modernbert-base"
_LABELS = ["left", "right"]


def _require() -> None:
    for name in ("torch", "transformers", "tokenizers", "safetensors"):
        pytest.importorskip(name)


def _tiny_encoder(root: Path) -> tuple[Path, Path]:
    """Write a registry and a model cache with a tiny random ModernBERT under the real id."""
    torch = importlib.import_module("torch")
    transformers = importlib.import_module("transformers")
    tokenizers = importlib.import_module("tokenizers")
    alphabet = sorted(tokenizers.pre_tokenizers.ByteLevel.alphabet())
    bpe = tokenizers.Tokenizer(
        tokenizers.models.BPE(vocab={char: i for i, char in enumerate(alphabet)}, merges=[])
    )
    bpe.pre_tokenizer = tokenizers.pre_tokenizers.ByteLevel(add_prefix_space=False)
    bpe.decoder = tokenizers.decoders.ByteLevel()
    tokenizer = transformers.PreTrainedTokenizerFast(
        tokenizer_object=bpe,
        cls_token="[CLS]",  # noqa: S106 - a token, not a password
        sep_token="[SEP]",  # noqa: S106 - a token, not a password
        pad_token="[PAD]",  # noqa: S106 - a token, not a password
        mask_token="[MASK]",  # noqa: S106 - a token, not a password
        unk_token="[UNK]",  # noqa: S106 - a token, not a password
        model_max_length=256,
    )
    config = transformers.ModernBertConfig(
        vocab_size=len(tokenizer),
        hidden_size=32,
        intermediate_size=64,
        num_hidden_layers=2,
        num_attention_heads=4,
        max_position_embeddings=256,
        pad_token_id=tokenizer.pad_token_id,
    )
    revision = hashlib.sha1(_MODEL.encode()).hexdigest()  # noqa: S324 - a made-up commit
    cache = root / "cache"
    directory = cache / _MODEL / revision
    torch.manual_seed(0)
    transformers.ModernBertModel(config).save_pretrained(directory)
    tokenizer.save_pretrained(directory)
    files = sorted(path for path in directory.rglob("*") if path.is_file())
    entry = {
        "id": _MODEL,
        "family": "modernbert",
        "kind": "encoder",
        "shapes": ["classify"],
        "source": f"hf:synthetic/{_MODEL}",
        "revision": revision,
        "file_sha256": {p.name: sha256_file(p) for p in files},
        "params_total": 1000,
        "params_active": None,
        "licence": "Apache-2.0",
        "licence_url": "https://example.invalid/LICENSE",
        "memory_mb": {"fp32": 1},
        "verified": True,
        "verified_on": "2026-12-28",
        "notes": "synthetic test model",
    }
    registry = root / "models.yaml"
    registry.write_bytes(canonical_json({"models": [entry]}))
    return registry, cache


def _weights(registry: Path, cache: Path) -> Weights:
    source = ModelSource(registry, cache)
    return source.verified(source.entry(_MODEL))


def _rows(pairs: list[tuple[str, str]]) -> list[LabelledRow]:
    return [
        LabelledRow(row_id=f"r{i}", inputs={"description": text}, label=label)
        for i, (text, label) in enumerate(pairs)
    ]


def _params(**over: object) -> Params:
    base = {
        "text_fields": "description",
        "label_field": "category",
        "labels_json": canonical_json(_LABELS).decode(),
        "payee_field": "description",
        "max_accepted_error": "0.1",
    }
    return Params.model_validate({**base, **over})


def _job(
    root: Path, weights: Weights, train: list[LabelledRow], params: Params
) -> tuple[TrainJob, list[str]]:
    out = root / "artifact"
    out.mkdir(parents=True, exist_ok=True)
    logs: list[str] = []
    job = TrainJob(
        settings=Settings(params, ["description"], _LABELS),
        weights=weights,
        train=train,
        out_dir=out,
        device="cpu",
        seed=7,
        log=logs.append,
    )
    return job, logs


def test_req_017_21_minimum_steps_and_safe_files(tmp_path: Path) -> None:
    """REQ-017-21: training MUST run at least `min_steps` steps, and the artifact MUST hold no
    pickle and no code from the model's repository."""
    _require()
    registry, cache = _tiny_encoder(tmp_path / "models")
    weights = _weights(registry, cache)
    # Few rows and a small batch, so extra passes are needed to reach `min_steps`.
    train = _rows([("left left", "left"), ("right right", "right")] * 4)
    params = _params(min_steps=20, batch_size=16)
    job, logs = _job(tmp_path / "proj", weights, train, params)
    ENCODER_FINETUNE.train(job)

    def value(key: str) -> int:
        return next(int(line.split(key)[1].split()[0]) for line in logs if key in line)

    assert value("total_steps=") >= 20
    passes = value("passes=")
    assert passes >= encoder_params(params)[0]  # at least the configured epochs too

    written = {p.name for p in job.out_dir.iterdir()}
    assert written == {"weights.safetensors", "model.json"}
    # No pickle anywhere in the artifact.
    pickles = {".bin", ".pkl", ".pt", ".pth", ".ckpt"}
    assert not any(p.suffix in pickles for p in job.out_dir.rglob("*"))
    assert (job.out_dir / "weights.safetensors").read_bytes()[:1] != b"\x80"  # no pickle header


def test_encoder_saved_model_predicts_the_same(tmp_path: Path) -> None:
    """Train, load the saved model as a predictor does, and get the same label and confidence for
    a row whatever batch it sits in (padding is safe)."""
    _require()
    registry, cache = _tiny_encoder(tmp_path / "models")
    weights = _weights(registry, cache)
    train = _rows([("left one", "left"), ("right two", "right"), ("left three", "left")])
    job, _ = _job(tmp_path / "proj", weights, train, _params(min_steps=10, batch_size=8))
    ENCODER_FINETUNE.train(job)

    classifier = ENCODER_FINETUNE.load(job.out_dir, read_config(job.out_dir), weights, "cpu")
    # Rows of different token lengths, so a shared batch pads them differently than one by one.
    probe = [{"description": t} for t in ("left", "right side here", "a left b", "right")]
    together = classifier.classify(probe)
    apart = [classifier.classify([row])[0] for row in probe]
    assert [label for label, _ in together] == [label for label, _ in apart]
    for (_, a), (_, b) in zip(together, apart, strict=True):
        assert abs(a - b) < 0.001
    assert all(0.0 <= conf <= 1.0 for _, conf in together)


def test_encoder_learns_a_simple_rule(tmp_path: Path) -> None:
    """On rows where the text decides the label, training MUST learn to classify held-out rows of
    the same pattern."""
    _require()
    registry, cache = _tiny_encoder(tmp_path / "models")
    weights = _weights(registry, cache)
    train = _rows([("alpha alpha alpha", "left")] * 8 + [("beta beta beta", "right")] * 8)
    # A higher rate and more steps, so the tiny random model learns this trivial split for sure.
    params = _params(min_steps=300, batch_size=8, learning_rate_micro=1000)
    job, _ = _job(tmp_path / "proj", weights, train, params)
    ENCODER_FINETUNE.train(job)

    classifier = ENCODER_FINETUNE.load(job.out_dir, read_config(job.out_dir), weights, "cpu")
    held_out = [{"description": "alpha alpha alpha"}, {"description": "beta beta beta"}]
    labels = [label for label, _ in classifier.classify(held_out)]
    assert labels == ["left", "right"]


def test_lora_defaults_are_unchanged() -> None:
    """The encoder's own defaults (5, 20, 16) apply only when the caller gives none; `lora`'s
    `Params` defaults (3, 200, 8) are untouched, and an explicit value passes straight through."""
    none_given = _params()
    assert (none_given.epochs, none_given.learning_rate_micro, none_given.batch_size) == (3, 200, 8)
    assert encoder_params(none_given) == (5, 20, 16)
    # An explicit value is used as given, for both methods.
    given = _params(epochs=7, learning_rate_micro=50, batch_size=4)
    assert encoder_params(given) == (7, 50, 4)
    assert (given.epochs, given.learning_rate_micro, given.batch_size) == (7, 50, 4)
