"""The `local-cuda` backend: `embedding_head` and `lora` jobs on an NVIDIA GPU (SPEC-009 1.4).

Nothing leaves the machine: weights come from the hash-checked model cache and the hub stays
offline. The `cuda` extra is imported only when a capability, a job or a prediction needs it.
"""

import importlib.util
from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar, Final, Literal, override

from subledger.backends.base import ArtifactManifest, Predictor
from subledger.backends.torch_common.backend import TorchBackend
from subledger.backends.torch_common.embedding import EMBEDDING_HEAD
from subledger.backends.torch_common.lora import LORA
from subledger.backends.torch_common.method import Method, load_method_predictor
from subledger.backends.torch_common.ml import load_ml
from subledger.backends.torch_common.weights import ModelSource
from subledger.core import ErrorCode, SubledgerError

__all__ = ["BACKEND_NAME", "METHODS", "LocalCudaBackend", "load_cuda_predictor"]

BACKEND_NAME: Final = "local-cuda"
METHODS: Final[Mapping[str, Method]] = {"embedding_head": EMBEDDING_HEAD, "lora": LORA}
_MODULES: Final = (
    "torch",
    "transformers",
    "tokenizers",
    "safetensors",
    "peft",
    "accelerate",
    "bitsandbytes",
)
_INSTALL_CUDA: Final = 'pip install "subledger[cuda]"'


def _not_ready_reason() -> str | None:
    if any(importlib.util.find_spec(name) is None for name in _MODULES):
        return _INSTALL_CUDA
    try:
        torch = load_ml("torch")
    except (ImportError, OSError) as err:  # OSError: a CUDA library does not load
        return f"PyTorch does not load ({type(err).__name__}). {_INSTALL_CUDA}"
    if not torch.cuda.is_available():
        return "No CUDA device. local-cuda needs an NVIDIA GPU and a current driver."
    return None


class LocalCudaBackend(TorchBackend):
    name: ClassVar[str] = BACKEND_NAME
    hardware: ClassVar[tuple[Literal["cpu", "mlx", "cuda"], ...]] = ("cuda",)
    handle_prefix: ClassVar[str] = "cu_"
    worker_module: ClassVar[str] = "subledger.backends.local_cuda.worker"
    methods: ClassVar[Mapping[str, Method]] = METHODS

    @override
    def not_ready_reason(self) -> str | None:
        return _not_ready_reason()


def load_cuda_predictor(artifact_dir: Path, manifest: ArtifactManifest) -> Predictor:
    """The predictor of a `local-cuda` artifact. It needs the CUDA device, like training."""
    reason = _not_ready_reason()
    if reason is not None:
        raise SubledgerError(
            ErrorCode.E_BACKEND_UNAVAILABLE, "local-cuda cannot predict here.", reason
        )
    return load_method_predictor(
        artifact_dir, manifest, METHODS, device="cuda", source=ModelSource()
    )
