"""The `local-cuda` backend: training jobs on an NVIDIA GPU (SPEC-009 1.4 and 1.6).

Nothing leaves the machine: weights come from the hash-checked model cache and the hub stays
offline. The calling process imports the `cuda` extra only to predict: capabilities and `submit`
ask a short subprocess whether CUDA is there, once. A card without native bf16 does not offer
`lora` or `pair_reranker`.
"""

import functools
import importlib.util
import os
import subprocess
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Final, Literal, override

from subledger.backends.base import ArtifactManifest, Predictor
from subledger.backends.torch_common.backend import TorchBackend
from subledger.backends.torch_common.device import make_deterministic
from subledger.backends.torch_common.embedding import EMBEDDING_HEAD
from subledger.backends.torch_common.encoder import ENCODER_FINETUNE
from subledger.backends.torch_common.lora import LORA, NEEDS_BF16
from subledger.backends.torch_common.method import Method, load_method_predictor
from subledger.backends.torch_common.ml import OFFLINE_ENV
from subledger.backends.torch_common.params import PAIR_METHOD
from subledger.backends.torch_common.reranker import PAIR_RERANKER
from subledger.backends.torch_common.weights import ModelSource
from subledger.core import ErrorCode, SubledgerError

__all__ = [
    "BACKEND_NAME",
    "METHODS",
    "MODULES",
    "CudaProbe",
    "LocalCudaBackend",
    "load_cuda_predictor",
    "probe_cuda",
]

BACKEND_NAME: Final = "local-cuda"
METHODS: Final[Mapping[str, Method]] = {
    "embedding_head": EMBEDDING_HEAD,
    "encoder_finetune": ENCODER_FINETUNE,
    "lora": LORA,
    PAIR_METHOD: PAIR_RERANKER,
}
MODULES: Final = (
    "torch",
    "transformers",
    "tokenizers",
    "safetensors",
    "peft",
    "accelerate",
    "bitsandbytes",
)
_INSTALL_CUDA: Final = 'pip install "subledger[cuda]"'
_PROBE: Final = (
    "import torch; cuda = torch.cuda; "
    "print('none' if not cuda.is_available() else "
    "'bf16' if cuda.is_bf16_supported(including_emulation=False) else 'no-bf16')"
)
_PROBE_SECONDS: Final = 600  # a first import on Windows can take minutes while it is scanned


@dataclass(frozen=True, slots=True)
class CudaProbe:
    """What the machine can do: why no job runs, or None, and whether it has native bf16."""

    reason: str | None
    bf16: bool = False


@functools.cache
def probe_cuda() -> CudaProbe:
    """Import PyTorch in a subprocess and ask it about CUDA. Cached."""
    done = subprocess.run(  # noqa: S603 - this interpreter and a fixed program, no shell
        [sys.executable, "-P", "-c", _PROBE],
        capture_output=True,
        text=True,
        check=False,
        timeout=_PROBE_SECONDS,
        env={**os.environ, **OFFLINE_ENV},
    )
    if done.returncode != 0:
        return CudaProbe(f"PyTorch does not load. {_INSTALL_CUDA}")
    found = done.stdout.strip()
    if found not in ("bf16", "no-bf16"):
        return CudaProbe("No CUDA device. local-cuda needs an NVIDIA GPU and a current driver.")
    return CudaProbe(None, bf16=found == "bf16")


def _probe() -> CudaProbe:
    if any(importlib.util.find_spec(name) is None for name in MODULES):
        return CudaProbe(_INSTALL_CUDA)
    try:
        return probe_cuda()
    except (OSError, subprocess.TimeoutExpired) as err:  # not cached: the next call asks again
        return CudaProbe(f"The CUDA check did not finish ({type(err).__name__}).")


class LocalCudaBackend(TorchBackend):
    name: ClassVar[str] = BACKEND_NAME
    hardware: ClassVar[tuple[Literal["cpu", "mlx", "cuda"], ...]] = ("cuda",)
    handle_prefix: ClassVar[str] = "cu_"
    worker_module: ClassVar[str] = "subledger.backends.local_cuda.worker"
    methods: ClassVar[Mapping[str, Method]] = METHODS

    @override
    def not_ready_reason(self) -> str | None:
        return _probe().reason

    @override
    def unavailable_methods(self) -> Mapping[str, str]:
        probe = _probe()
        if probe.reason is not None or probe.bf16:
            return {}
        return dict.fromkeys(("lora", PAIR_METHOD), NEEDS_BF16)


def load_cuda_predictor(artifact_dir: Path, manifest: ArtifactManifest) -> Predictor:
    """The predictor of a `local-cuda` artifact. It needs the CUDA device, like training."""
    reason = _probe().reason
    if reason is not None:
        raise SubledgerError(
            ErrorCode.E_BACKEND_UNAVAILABLE, "local-cuda cannot predict here.", reason
        )
    make_deterministic("cuda")  # as in the worker, so the same rows get the same answers
    return load_method_predictor(
        artifact_dir, manifest, METHODS, device="cuda", source=ModelSource()
    )
