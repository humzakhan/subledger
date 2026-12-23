"""The `local-mlx` backend: `embedding_head` and `lora` jobs on an Apple GPU (SPEC-009 1.4).

`embedding_head` runs with torch on MPS, and `lora` with `mlx-lm` (ADR-021). Nothing leaves the
machine: weights come from the hash-checked model cache and the hub stays offline. The `mlx` extra
is imported only when a capability, a job or a prediction needs it, so this package imports on
every platform.
"""

import importlib.util
import platform
from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar, Final, Literal, override

from subledger.backends.base import (
    MANIFEST_FILE,
    ArtifactManifest,
    JobHandle,
    Predictor,
)
from subledger.backends.local_mlx.lineage import read_device
from subledger.backends.local_mlx.lora import mlx_lora
from subledger.backends.local_mlx.runtime import AppleMlxRuntime, MlxRuntime
from subledger.backends.torch_common.backend import TorchBackend
from subledger.backends.torch_common.device import make_deterministic
from subledger.backends.torch_common.embedding import EMBEDDING_HEAD
from subledger.backends.torch_common.method import Method, load_method_predictor
from subledger.backends.torch_common.ml import load_ml
from subledger.backends.torch_common.weights import ModelSource
from subledger.core import ErrorCode, SubledgerError, atomic_write_bytes, canonical_json

__all__ = [
    "BACKEND_NAME",
    "METHODS",
    "LocalMlxBackend",
    "load_mlx_predictor",
    "mlx_methods",
]

BACKEND_NAME: Final = "local-mlx"
_MODULES: Final = ("mlx", "mlx_lm", "torch", "transformers", "tokenizers", "safetensors")
_INSTALL_MLX: Final = 'pip install "subledger[mlx]"'


def mlx_methods(runtime: MlxRuntime) -> Mapping[str, Method]:
    """The two methods of `local-mlx`, with `lora` on `runtime`."""
    return {"embedding_head": EMBEDDING_HEAD, "lora": mlx_lora(runtime)}


METHODS: Final[Mapping[str, Method]] = mlx_methods(AppleMlxRuntime())


def _not_ready_reason() -> str | None:
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        return "local-mlx needs macOS on Apple silicon."
    if any(importlib.util.find_spec(name) is None for name in _MODULES):
        return _INSTALL_MLX
    try:
        torch, mx = load_ml("torch"), load_ml("mlx.core")
    except (ImportError, OSError) as err:  # OSError: a native library does not load
        return f"MLX or PyTorch does not load ({type(err).__name__}). {_INSTALL_MLX}"
    if not (mx.metal.is_available() and torch.backends.mps.is_available()):
        return "No Metal GPU. local-mlx needs an Apple silicon GPU."
    return None


class LocalMlxBackend(TorchBackend):
    name: ClassVar[str] = BACKEND_NAME
    hardware: ClassVar[tuple[Literal["cpu", "mlx", "cuda"], ...]] = ("mlx",)
    handle_prefix: ClassVar[str] = "mx_"
    worker_module: ClassVar[str] = "subledger.backends.local_mlx.worker"
    methods: ClassVar[Mapping[str, Method]] = METHODS

    @override
    def not_ready_reason(self) -> str | None:
        return _not_ready_reason()

    @override
    def fetch_artifacts(self, handle: JobHandle, dest: Path) -> ArtifactManifest:
        """As the torch backends, plus the GPU and driver that the worker recorded."""
        fetched = super().fetch_artifacts(handle, dest)
        job_dir, _ = self._job(handle)
        device = read_device(job_dir)
        manifest = fetched.model_copy(
            update={"gpu_name": device.gpu_name, "driver_version": device.driver_version}
        )
        atomic_write_bytes(dest / MANIFEST_FILE, canonical_json(manifest.model_dump(mode="json")))
        return manifest


def load_mlx_predictor(artifact_dir: Path, manifest: ArtifactManifest) -> Predictor:
    """The predictor of a `local-mlx` artifact. It needs the Apple GPU, like training."""
    reason = _not_ready_reason()
    if reason is not None:
        raise SubledgerError(
            ErrorCode.E_BACKEND_UNAVAILABLE, "local-mlx cannot predict here.", reason
        )
    make_deterministic("mps")  # as in the worker, so the same rows get the same answers
    return load_method_predictor(
        artifact_dir, manifest, METHODS, device="mps", source=ModelSource()
    )
