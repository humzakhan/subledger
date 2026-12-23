"""The `lora` method on MLX: a LoRA adapter on a Qwen3.5 model (REQ-009-37).

The prompt, the label scoring and the grouping by length are those of `torch_common.lora`, so
`local-mlx` and `local-cuda` ask a model the same question. Only the tensor work differs, and it
is behind `MlxRuntime`.
"""

import gc
import math
import random
from collections.abc import Mapping, Sequence
from functools import partial
from pathlib import Path
from typing import Final

from subledger.backends.local_mlx.runtime import MlxRuntime, ScoredIds
from subledger.backends.torch_common.device import Dtype, compute_dtype
from subledger.backends.torch_common.lora import Prompt, group_by_length
from subledger.backends.torch_common.method import (
    Method,
    ModelConfig,
    TrainJob,
    row_texts,
    write_config,
)
from subledger.backends.torch_common.weights import Weights
from subledger.core import JsonValue, atomic_write_bytes, canonical_json
from subledger.registry.models import ModelEntry, ModelKind, Quant

__all__ = ["ADAPTER_CONFIG", "ADAPTER_WEIGHTS", "mlx_lora"]

# The file names `mlx_lm.tuner.utils.load_adapters` reads.
ADAPTER_CONFIG: Final = "adapter_config.json"
ADAPTER_WEIGHTS: Final = "adapters.safetensors"
# `mlx-lm` multiplies the update by `scale`: 2 is the alpha / rank of `local-cuda`.
_SCALE: Final = 2


def _quant(entry: ModelEntry, dtype: Dtype) -> Quant:
    return "fp32" if dtype == "float32" else "fp16"


def _train(job: TrainJob, *, runtime: MlxRuntime) -> dict[str, int]:
    params = job.settings.params
    entry = job.weights.entry
    dtype = compute_dtype(job.device)
    # The prompt lists every configured label, so it does not depend on the train rows.
    prompt = Prompt(job.weights.directory, job.settings.labels, params.max_length)
    texts = row_texts([row.inputs for row in job.train], job.settings.text_fields)
    sequences: list[ScoredIds] = []
    for row, text in zip(job.train, texts, strict=True):
        target = prompt.labels[job.settings.labels.index(row.label)]
        sequences.append(([*prompt.context(text), *target], len(target)))

    lora_parameters = {"rank": params.lora_rank, "scale": _SCALE, "dropout": 0}
    session = runtime.train_session(
        job.weights.directory,
        lora_parameters,
        dtype=dtype,
        learning_rate=params.learning_rate_micro / 1e6,
        seed=job.seed,
    )
    order = list(range(len(sequences)))
    rng = random.Random(job.seed)  # noqa: S311 - shuffling, not security
    for epoch in range(params.epochs):
        rng.shuffle(order)
        total = 0.0
        for start in range(0, len(order), params.batch_size):
            batch = [sequences[index] for index in order[start : start + params.batch_size]]
            groups = [[batch[i] for i in group] for group in group_by_length(batch)]
            total += session.step(groups, len(batch))
        job.log(f"epoch={epoch + 1} mean_row_loss={total / len(order):.4f}")

    session.save_adapter(job.out_dir / ADAPTER_WEIGHTS)
    # The adapter names the base model by id: no local path goes into an artifact.
    adapter: dict[str, JsonValue] = {
        "fine_tune_type": "lora",
        "num_layers": session.num_layers,
        "lora_parameters": dict(lora_parameters),
        "model": entry.id,
        "revision": str(entry.revision),
    }
    atomic_write_bytes(job.out_dir / ADAPTER_CONFIG, canonical_json(adapter))
    write_config(
        job.out_dir,
        ModelConfig(
            base_model=entry.id,
            revision=str(entry.revision),
            text_fields=job.settings.text_fields,
            classes=job.settings.labels,
            max_length=params.max_length,
            batch_size=params.batch_size,
            dtype=dtype,
        ),
    )
    peak = runtime.peak_memory_bytes() // 2**20
    job.log(f"trained labels={len(job.settings.labels)} dtype={dtype} peak_memory_mb={peak}")
    del session
    gc.collect()
    return {"mlx": job.seed, "shuffle": job.seed}


def _softmax_best(scores: Sequence[float]) -> tuple[int, float]:
    """The position of the highest score and its softmax probability."""
    top = max(scores)
    weights = [math.exp(score - top) for score in scores]
    best = scores.index(top)
    return best, min(1.0, weights[best] / math.fsum(weights))


class _AdapterClassifier:
    def __init__(
        self,
        artifact_dir: Path,
        config: ModelConfig,
        weights: Weights,
        runtime: MlxRuntime,
    ) -> None:
        self._scorer = runtime.scorer(weights.directory, artifact_dir, dtype=config.dtype)
        self._config = config
        self._prompt = Prompt(weights.directory, config.classes, config.max_length)

    def classify(self, rows: Sequence[Mapping[str, JsonValue]]) -> list[tuple[str, float]]:
        labels = self._prompt.labels
        sequences: list[ScoredIds] = [
            ([*context, *label], len(label))
            for context in map(self._prompt.context, row_texts(rows, self._config.text_fields))
            for label in labels
        ]
        scores = [0.0] * len(sequences)
        size = self._config.batch_size
        for group in group_by_length(sequences):
            for start in range(0, len(group), size):
                part = group[start : start + size]
                found = self._scorer.log_likelihoods([sequences[i] for i in part])
                for position, score in zip(part, found, strict=True):
                    scores[position] = score
        results: list[tuple[str, float]] = []
        for start in range(0, len(sequences), len(labels)):
            best, confidence = _softmax_best(scores[start : start + len(labels)])
            results.append((self._config.classes[best], confidence))
        return results


def mlx_lora(runtime: MlxRuntime) -> Method:
    """The `lora` method on `runtime`. The device name of a job is not used: MLX has one GPU."""

    def load(
        artifact_dir: Path, config: ModelConfig, weights: Weights, _: str
    ) -> _AdapterClassifier:
        return _AdapterClassifier(artifact_dir, config, weights, runtime)

    return Method(
        kind=ModelKind.GENERATIVE,
        files=(ADAPTER_CONFIG, ADAPTER_WEIGHTS),
        libraries=runtime.libraries,
        quant=_quant,
        train=partial(_train, runtime=runtime),
        load=load,
    )
