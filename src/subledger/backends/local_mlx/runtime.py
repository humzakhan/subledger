"""The thin seam to `mlx` and `mlx-lm`: every call into them is in this file.

`lora.py` holds the logic and depends on the Protocols here, so it runs on any machine with a
stand-in runtime. Models load from a local directory only, with no model code from that directory,
and `load_ml` turns the hub and its kernels off before the first import (REQ-009-35).
"""

import platform
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Protocol

from subledger.backends.local_mlx.lineage import DeviceRecord
from subledger.backends.torch_common.device import Dtype
from subledger.backends.torch_common.ml import Dynamic, load_ml

__all__ = [
    "AppleMlxRuntime",
    "MlxRuntime",
    "ScoredIds",
    "Scorer",
    "TrainSession",
]

# `(token ids, scored)`: the log-probability of the last `scored` ids is what counts.
type ScoredIds = tuple[list[int], int]

_LIBRARIES: Final = ("mlx", "mlx-lm")
_UNNAMED_GPU: Final = "Apple GPU"


class TrainSession(Protocol):
    """A base model with a new LoRA adapter and its optimiser."""

    @property
    def num_layers(self) -> int:
        """How many decoder layers carry the adapter."""
        ...

    def step(self, groups: Sequence[Sequence[ScoredIds]], batch_size: int) -> float:
        """One optimiser step on one batch. Return the summed loss of its rows.

        Each group holds sequences of one length and one scored length.
        """
        ...

    def save_adapter(self, path: Path) -> None:
        """Write the trained tensors as safetensors."""
        ...


class Scorer(Protocol):
    def log_likelihoods(self, sequences: Sequence[ScoredIds]) -> list[float]:
        """The summed log-probability of each sequence. All have one length and scored length."""
        ...


class MlxRuntime(Protocol):
    @property
    def libraries(self) -> tuple[str, ...]:
        """The distributions a job records besides the common ones."""
        ...

    def limit_cache(self, limit_bytes: int) -> None:
        """Cap the freed GPU buffers that this process keeps for reuse."""
        ...

    def train_session(
        self,
        weights_dir: Path,
        lora_parameters: Mapping[str, int],
        *,
        dtype: Dtype,
        learning_rate: float,
        seed: int,
    ) -> TrainSession: ...

    def scorer(self, weights_dir: Path, adapter_dir: Path, *, dtype: Dtype) -> Scorer: ...

    def peak_memory_bytes(self) -> int: ...

    def device(self) -> DeviceRecord: ...


def _load_model(directory: Path, dtype: Dtype) -> Dynamic:
    utils = load_ml("mlx_lm.utils")
    # `load_model` reads local files only. `mlx_lm.load` could reach for the hub.
    model, _ = utils.load_model(directory, lazy=False, strict=True, trust_remote_code=False)
    _cast_floats(model, dtype)
    return model


def _cast_floats(model: Dynamic, dtype: Dtype) -> None:
    """Cast the floating tensors to `dtype`, but those the model keeps, as `mlx_lm.convert`.

    `Module.set_dtype` casts every one. Qwen3.5 keeps `A_log` as stored.
    """
    mx, utils = load_ml("mlx.core"), load_ml("mlx.utils")
    target = getattr(mx, dtype)
    casts: Dynamic = getattr(model, "cast_predicate", None)  # says which paths to cast

    def cast(path: str, value: Dynamic) -> Dynamic:
        if (casts is None or casts(path)) and mx.issubdtype(value.dtype, mx.floating):
            return value.astype(target)
        return value

    model.update(utils.tree_map_with_path(cast, model.parameters()))


def _log_likelihoods(model: Dynamic, sequences: Sequence[ScoredIds]) -> Dynamic:
    """The output layer runs on the scored positions only: the vocabulary is large."""
    mx = load_ml("mlx.core")
    scored = sequences[0][1]
    ids = mx.array([ids for ids, _ in sequences], mx.int32)
    core = getattr(model, "language_model", model)  # Qwen3.5 wraps its text model
    hidden = core.model(ids)[:, -scored - 1 : -1]
    head = core.lm_head if hasattr(core, "lm_head") else core.model.embed_tokens.as_linear
    logits = head(hidden).astype(mx.float32)
    log_probs = logits - mx.logsumexp(logits, axis=-1, keepdims=True)
    picked = mx.take_along_axis(log_probs, ids[:, -scored:, None], axis=-1)
    return picked.squeeze(-1).sum(axis=1)


@dataclass(frozen=True, slots=True)
class _AppleTrainSession:
    model: Dynamic
    optimiser: Dynamic
    num_layers: int

    def step(self, groups: Sequence[Sequence[ScoredIds]], batch_size: int) -> float:
        mx, nn, utils = load_ml("mlx.core"), load_ml("mlx.nn"), load_ml("mlx.utils")

        def loss(model: Dynamic, group: Sequence[ScoredIds]) -> Dynamic:
            return -_log_likelihoods(model, group).sum() / batch_size

        value_and_grad = nn.value_and_grad(self.model, loss)
        total = 0.0
        grads: Dynamic = None
        for group in groups:
            value, found = value_and_grad(self.model, group)
            grads = found if grads is None else utils.tree_map(mx.add, grads, found)
            mx.eval(value, grads)
            total += float(value.item()) * batch_size
        self.optimiser.update(self.model, grads)
        mx.eval(self.model.parameters(), self.optimiser.state)
        return total

    def save_adapter(self, path: Path) -> None:
        mx, utils = load_ml("mlx.core"), load_ml("mlx.utils")
        weights = dict(utils.tree_flatten(self.model.trainable_parameters()))
        mx.save_safetensors(str(path), weights)


@dataclass(frozen=True, slots=True)
class _AppleScorer:
    model: Dynamic

    def log_likelihoods(self, sequences: Sequence[ScoredIds]) -> list[float]:
        return list(_log_likelihoods(self.model, sequences).tolist())


class AppleMlxRuntime:
    """MLX on an Apple GPU. Making one imports nothing."""

    @property
    def libraries(self) -> tuple[str, ...]:
        return _LIBRARIES

    def limit_cache(self, limit_bytes: int) -> None:
        load_ml("mlx.core").set_cache_limit(limit_bytes)

    def train_session(
        self,
        weights_dir: Path,
        lora_parameters: Mapping[str, int],
        *,
        dtype: Dtype,
        learning_rate: float,
        seed: int,
    ) -> TrainSession:
        mx, optimizers = load_ml("mlx.core"), load_ml("mlx.optimizers")
        mx.random.seed(seed)  # before the adapter is initialised
        model = _load_model(weights_dir, dtype)
        model.freeze()
        num_layers = len(model.layers)
        load_ml("mlx_lm.tuner.utils").linear_to_lora_layers(
            model, num_layers, dict(lora_parameters)
        )
        # The Qwen3.5 training path keeps a state per token: without this it does not fit 8 GB.
        load_ml("mlx_lm.tuner.trainer").grad_checkpoint(model.layers[0])
        model.train()
        optimiser = optimizers.AdamW(learning_rate=learning_rate, bias_correction=True)
        return _AppleTrainSession(model, optimiser, num_layers)

    def scorer(self, weights_dir: Path, adapter_dir: Path, *, dtype: Dtype) -> Scorer:
        model = _load_model(weights_dir, dtype)
        load_ml("mlx_lm.tuner.utils").load_adapters(model, str(adapter_dir))
        model.freeze()
        model.eval()
        return _AppleScorer(model)

    def peak_memory_bytes(self) -> int:
        return int(load_ml("mlx.core").get_peak_memory())

    def device(self) -> DeviceRecord:
        """The GPU, and macOS as the driver: Metal ships with the system."""
        info = load_ml("mlx.core").device_info()
        # The keys depend on the device, and the job has no lock yet: never fail here.
        name = info.get("device_name") or info.get("architecture") or _UNNAMED_GPU
        return DeviceRecord(gpu_name=str(name), driver_version=f"macOS {platform.mac_ver()[0]}")
