"""The `local-cuda` backend: `embedding_head` and `lora` jobs on an NVIDIA GPU (SPEC-009 1.4).

Nothing leaves the machine: weights come from the hash-checked model cache and the hub stays
offline. The calling process imports the `cuda` extra only to predict: capabilities and `submit`
ask a short subprocess whether CUDA is there, once.
"""

import functools
import importlib.util
import os
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar, Final, Literal, override

from subledger.backends.base import ArtifactManifest, Predictor
from subledger.backends.torch_common.backend import TorchBackend
from subledger.backends.torch_common.device import make_deterministic
from subledger.backends.torch_common.embedding import EMBEDDING_HEAD
from subledger.backends.torch_common.lora import LORA
from subledger.backends.torch_common.method import Method, load_method_predictor
from subledger.backends.torch_common.ml import OFFLINE_ENV
from subledger.backends.torch_common.weights import ModelSource
from subledger.core import ErrorCode, SubledgerError

__all__ = ["BACKEND_NAME", "METHODS", "LocalCudaBackend", "load_cuda_predictor", "probe_cuda"]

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
_PROBE: Final = "import torch; print('cuda' if torch.cuda.is_available() else 'none')"
_PROBE_SECONDS: Final = 600  # a first import on Windows can take minutes while it is scanned


@functools.cache
def probe_cuda() -> str | None:
    """Import PyTorch in a subprocess and say why CUDA cannot run, or None. Cached."""
    done = subprocess.run(  # noqa: S603 - this interpreter and a fixed program, no shell
        [sys.executable, "-P", "-c", _PROBE],
        capture_output=True,
        text=True,
        check=False,
        timeout=_PROBE_SECONDS,
        env={**os.environ, **OFFLINE_ENV},
    )
    if done.returncode != 0:
        return f"PyTorch does not load. {_INSTALL_CUDA}"
    if done.stdout.strip() != "cuda":
        return "No CUDA device. local-cuda needs an NVIDIA GPU and a current driver."
    return None


def _not_ready_reason() -> str | None:
    if any(importlib.util.find_spec(name) is None for name in _MODULES):
        return _INSTALL_CUDA
    try:
        return probe_cuda()
    except (OSError, subprocess.TimeoutExpired) as err:  # not cached: the next call asks again
        return f"The CUDA check did not finish ({type(err).__name__})."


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
    make_deterministic("cuda")  # as in the worker, so the same rows get the same answers
    return load_method_predictor(
        artifact_dir, manifest, METHODS, device="cuda", source=ModelSource()
    )
