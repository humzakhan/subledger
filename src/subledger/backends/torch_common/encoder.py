"""The `encoder_finetune` method: a small encoder model trained whole (SPEC-017 1.4).

A linear head sits on the mean of the token vectors where the attention mask is 1 (every token of
the row counts). The body and the head train together: AdamW with weight decay on the weight
matrices only, gradient clipping, and a linear warm-up then a linear decay to zero.

The artifact holds the whole trained model as float32 safetensors and `model.json`. Loading builds
the body from the cached, hash-checked config and fills it from the file with strict key checks, so
no pickle and no code from the model's repository runs. The tokenizer comes from the same cache.

`lora.fit_adapter` is not reused: it trains an adapter on grouped, unpadded sequences by a
log-likelihood, with no warm-up, decay or schedule, and keeps no classification head. The encoder
pads, pools over the mask, learns cross-entropy through a head, and needs the schedule. A small
loop here is the smaller diff than extending that one with four options it would ignore.
"""

import math
import random
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Final

from subledger.backends.torch_common.device import Dtype, compute_dtype
from subledger.backends.torch_common.method import (
    Method,
    ModelConfig,
    TrainJob,
    finite_confidence,
    row_texts,
    write_config,
)
from subledger.backends.torch_common.ml import Dynamic, load_ml
from subledger.backends.torch_common.params import Params
from subledger.backends.torch_common.weights import Weights
from subledger.core import ErrorCode, JsonValue, SubledgerError
from subledger.registry.models import ModelEntry, ModelKind, Quant

__all__ = ["ENCODER_FINETUNE", "ENCODER_WEIGHTS_FILE", "encoder_params"]

ENCODER_WEIGHTS_FILE: Final = "weights.safetensors"
_HEAD_INIT_STD: Final = 0.02  # small seeded head weights
_MATRIX_DIMS: Final = 2  # a weight matrix has two or more dims; biases and norms have one
# The encoder's own defaults; `lora` keeps the `Params` defaults when the caller gives none.
_DEFAULT_EPOCHS: Final = 5
_DEFAULT_LEARNING_RATE_MICRO: Final = 20  # 2e-5
_DEFAULT_BATCH_SIZE: Final = 16


def encoder_params(params: Params) -> tuple[int, int, int]:
    """`(epochs, learning_rate_micro, batch_size)`: the encoder defaults unless the caller set them.

    `lora` and `embedding_head` read the fields straight, so their defaults never change here.
    """
    given = params.model_fields_set
    epochs = params.epochs if "epochs" in given else _DEFAULT_EPOCHS
    rate = (
        params.learning_rate_micro
        if "learning_rate_micro" in given
        else _DEFAULT_LEARNING_RATE_MICRO
    )
    batch = params.batch_size if "batch_size" in given else _DEFAULT_BATCH_SIZE
    return epochs, rate, batch


def _assert_splits_special(tokenizer: Dynamic) -> None:
    """A special token written in a document must stay plain text, as the registry promises."""
    specials = [token for token in tokenizer.all_special_tokens if token]
    for token in specials:
        ids = tokenizer(token, add_special_tokens=False).input_ids
        if len(ids) == 1 and ids[0] in tokenizer.all_special_ids:
            raise SubledgerError(
                ErrorCode.E_CHECK_FAILED,
                "The tokenizer does not split special tokens, so a document could imitate one.",
            )


def _tokenizer(directory: Path) -> Dynamic:
    transformers = load_ml("transformers")
    tokenizer = transformers.AutoTokenizer.from_pretrained(
        directory,
        local_files_only=True,
        trust_remote_code=False,
        split_special_tokens=True,  # a special token in a document stays plain text
    )
    _assert_splits_special(tokenizer)
    return tokenizer


def _mean_pool(hidden: Dynamic, mask: Dynamic) -> Dynamic:
    """The mean of the token vectors where `mask` is 1, counting every token of the row."""
    weights = mask.unsqueeze(-1).to(hidden.dtype)
    summed = (hidden * weights).sum(dim=1)
    counts = weights.sum(dim=1).clamp(min=1.0)
    return summed / counts


def _new_head(hidden_size: int, n_classes: int, seed: int) -> Dynamic:
    """A linear head with a zero bias and small seeded weights (not subclassing `nn.Module`)."""
    torch = load_ml("torch")
    head = torch.nn.Linear(hidden_size, n_classes)
    generator = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        head.weight.normal_(0.0, _HEAD_INIT_STD, generator=generator)
        head.bias.zero_()
    return head


def _logits(body: Dynamic, head: Dynamic, input_ids: Dynamic, attention_mask: Dynamic) -> Dynamic:
    hidden = body(
        input_ids=input_ids, attention_mask=attention_mask, use_cache=False
    ).last_hidden_state
    return head(_mean_pool(hidden, attention_mask))


def _parameters(body: Dynamic, head: Dynamic) -> list[Dynamic]:
    return [*body.parameters(), *head.parameters()]


def _state_dict(body: Dynamic, head: Dynamic) -> dict[str, Dynamic]:
    """The whole model's float32 tensors under `body.` and `head.` prefixes, for safetensors."""
    state = {f"body.{name}": tensor for name, tensor in body.state_dict().items()}
    state.update({f"head.{name}": tensor for name, tensor in head.state_dict().items()})
    return {name: tensor.detach().cpu().float().contiguous() for name, tensor in state.items()}


def _load_state(body: Dynamic, head: Dynamic, state: Mapping[str, Dynamic]) -> None:
    """Fill the body and the head from the file with strict key checks (no pickle, no repo code)."""
    parts: dict[str, dict[str, Dynamic]] = {"body": {}, "head": {}}
    for name, tensor in state.items():
        prefix, _, rest = name.partition(".")
        if prefix not in parts or not rest:
            raise SubledgerError(
                ErrorCode.E_CHECK_FAILED, "The weights file has an unexpected key."
            )
        parts[prefix][rest] = tensor
    body.load_state_dict(parts["body"], strict=True)
    head.load_state_dict(parts["head"], strict=True)


def _load_body_from_pretrained(directory: Path) -> tuple[Dynamic, int]:
    torch, transformers = load_ml("torch"), load_ml("transformers")
    body = transformers.AutoModel.from_pretrained(
        directory,
        local_files_only=True,
        trust_remote_code=False,
        use_safetensors=True,
        use_kernels=False,  # no GPU kernel code from the Hub
        attn_implementation="sdpa",
        dtype=torch.float32,
    )
    return body, int(body.config.hidden_size)


def _build_body_from_config(directory: Path) -> tuple[Dynamic, int]:
    """Build the architecture from the cached config; the trained weights fill it from the file."""
    transformers = load_ml("transformers")
    config = transformers.AutoConfig.from_pretrained(
        directory, local_files_only=True, trust_remote_code=False
    )
    body = transformers.AutoModel.from_config(
        config, trust_remote_code=False, attn_implementation="sdpa"
    )
    return body, int(config.hidden_size)


def _autocast_dtype(device: str) -> Dtype | None:
    """bf16 for the forward pass on a card that has it; nothing on CPU or an older card."""
    return "bfloat16" if device == "cuda" and compute_dtype(device) == "bfloat16" else None


def _tokenize(tokenizer: Dynamic, texts: Sequence[str], *, max_length: int, device: str) -> Dynamic:
    return tokenizer(
        list(texts),
        padding=True,
        truncation=True,
        max_length=max_length,
        return_tensors="pt",
    ).to(device)


def _train(job: TrainJob) -> dict[str, int]:
    torch, safetensors = load_ml("torch"), load_ml("safetensors.torch")
    torch.manual_seed(job.seed)
    params = job.settings.classify_params()
    epochs, rate_micro, batch_size = encoder_params(params)
    present = {row.label for row in job.train}
    classes = [label for label in job.settings.labels if label in present]
    texts = row_texts([row.inputs for row in job.train], job.settings.text_fields)
    targets = [classes.index(row.label) for row in job.train]

    tokenizer = _tokenizer(job.weights.directory)
    body, hidden_size = _load_body_from_pretrained(job.weights.directory)
    head = _new_head(hidden_size, len(classes), job.seed)
    body.to(job.device).train()
    head.to(job.device).train()

    steps_per_epoch = max(1, math.ceil(len(texts) / batch_size))
    passes = max(epochs, math.ceil(params.min_steps / steps_per_epoch))
    total_steps = steps_per_epoch * passes
    warmup_steps = round(total_steps * params.warmup_percent / 100)
    parameters = _parameters(body, head)
    optimiser = _optimiser(parameters, rate_micro)
    scheduler = _scheduler(optimiser, warmup_steps, total_steps)
    autocast = _autocast_dtype(job.device)
    loss_fn = torch.nn.CrossEntropyLoss(reduction="mean")

    order = list(range(len(texts)))
    rng = random.Random(job.seed)  # noqa: S311 - shuffling, not security
    for epoch in range(passes):
        rng.shuffle(order)
        total = 0.0
        for start in range(0, len(order), batch_size):
            rows = order[start : start + batch_size]
            batch = _tokenize(
                tokenizer, [texts[i] for i in rows], max_length=params.max_length, device=job.device
            )
            labels = torch.tensor([targets[i] for i in rows], dtype=torch.long, device=job.device)
            with _maybe_autocast(job.device, autocast):
                logits = _logits(body, head, batch["input_ids"], batch["attention_mask"])
                loss = loss_fn(logits.float(), labels)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(parameters, 1.0)
            optimiser.step()
            scheduler.step()
            optimiser.zero_grad()
            total += float(loss.detach())
        mean = total / steps_per_epoch
        job.log(f"epoch={epoch + 1} steps={steps_per_epoch} mean_batch_loss={mean:.4f}")
    job.log(f"trained passes={passes} total_steps={total_steps} warmup_steps={warmup_steps}")

    safetensors.save_file(_state_dict(body, head), str(job.out_dir / ENCODER_WEIGHTS_FILE))
    write_config(
        job.out_dir,
        ModelConfig(
            base_model=job.weights.entry.id,
            revision=str(job.weights.entry.revision),
            text_fields=job.settings.text_fields,
            classes=classes,
            max_length=params.max_length,
            batch_size=batch_size,
        ),
    )
    return {"torch": job.seed, "shuffle": job.seed}


def _optimiser(parameters: Sequence[Dynamic], rate_micro: int) -> Dynamic:
    """AdamW with weight decay 0.01 on the weight matrices only."""
    torch = load_ml("torch")
    decay = [p for p in parameters if p.requires_grad and p.dim() >= _MATRIX_DIMS]
    plain = [p for p in parameters if p.requires_grad and p.dim() < _MATRIX_DIMS]
    return torch.optim.AdamW(
        [{"params": decay, "weight_decay": 0.01}, {"params": plain, "weight_decay": 0.0}],
        lr=rate_micro / 1e6,
    )


def _scheduler(optimiser: Dynamic, warmup_steps: int, total_steps: int) -> Dynamic:
    """Linear warm-up to the base rate, then a linear decay to zero."""
    torch = load_ml("torch")

    def factor(step: int) -> float:
        if step < warmup_steps:
            return (step + 1) / max(1, warmup_steps)
        remaining = total_steps - step
        return max(0.0, remaining / max(1, total_steps - warmup_steps))

    return torch.optim.lr_scheduler.LambdaLR(optimiser, factor)


def _maybe_autocast(device: str, dtype: Dtype | None) -> Dynamic:
    torch = load_ml("torch")
    if dtype is None:
        return torch.autocast(device_type="cpu", enabled=False)
    return torch.autocast(device_type=device, dtype=getattr(torch, dtype))


class _EncoderClassifier:
    def __init__(
        self, artifact_dir: Path, config: ModelConfig, weights: Weights, device: str
    ) -> None:
        safetensors = load_ml("safetensors.torch")
        self._tokenizer = _tokenizer(weights.directory)
        body, hidden_size = _build_body_from_config(weights.directory)
        head = _new_head(hidden_size, len(config.classes), seed=0)
        state = safetensors.load_file(str(artifact_dir / ENCODER_WEIGHTS_FILE))
        _load_state(body, head, state)  # strict key check; no pickle, no repo code
        self._body = body.to(device).eval()
        self._head = head.to(device).eval()
        self._config = config
        self._device = device

    def classify(self, rows: Sequence[Mapping[str, JsonValue]]) -> list[tuple[str, float]]:
        if not rows:
            return []
        torch = load_ml("torch")
        texts = row_texts(rows, self._config.text_fields)
        results: list[tuple[str, float]] = []
        for start in range(0, len(texts), self._config.batch_size):
            batch = _tokenize(
                self._tokenizer,
                texts[start : start + self._config.batch_size],
                max_length=self._config.max_length,
                device=self._device,
            )
            with torch.inference_mode():  # float32, no autocast
                logits = _logits(
                    self._body, self._head, batch["input_ids"], batch["attention_mask"]
                ).float()
                probabilities = logits.softmax(dim=1)
            for row in probabilities:
                best = int(row.argmax())
                results.append((self._config.classes[best], finite_confidence(float(row[best]))))
        return results


def _quant(entry: ModelEntry, dtype: Dtype) -> Quant:
    return "fp32"  # the whole model is kept and runs in float32


ENCODER_FINETUNE: Final = Method(
    kind=ModelKind.ENCODER,
    files=(ENCODER_WEIGHTS_FILE,),
    libraries=(),
    quant=_quant,
    train=_train,
    load=_EncoderClassifier,
)
