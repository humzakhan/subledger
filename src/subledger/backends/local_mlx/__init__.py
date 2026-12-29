"""The `local-mlx` backend: `embedding_head` and `lora` jobs on an Apple GPU (SPEC-009 1.4).

`embedding_head` runs with torch on MPS, and `lora` with `mlx-lm` (ADR-021). Nothing leaves the
machine: weights come from the hash-checked model cache and the hub stays offline. This package
imports on every platform, and only prediction imports the `mlx` extra in the calling process:
capabilities and `submit` ask a short subprocess whether Metal is there, once.
"""

import functools
import importlib.util
import os
import platform
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar, Final, Literal, override

from subledger.backends.base import (
    MANIFEST_FILE,
    ArtifactManifest,
    JobHandle,
    JobStatus,
    Predictor,
    resolve_output_dir,
)
from subledger.backends.local_mlx.lineage import read_device
from subledger.backends.local_mlx.lora import mlx_lora
from subledger.backends.local_mlx.oom import NO_VRAM, end_killed_job
from subledger.backends.local_mlx.runtime import AppleMlxRuntime, MlxRuntime
from subledger.backends.torch_common.backend import TorchBackend
from subledger.backends.torch_common.device import make_deterministic
from subledger.backends.torch_common.embedding import EMBEDDING_HEAD
from subledger.backends.torch_common.method import Method, load_method_predictor
from subledger.backends.torch_common.ml import OFFLINE_ENV
from subledger.backends.torch_common.weights import ModelSource
from subledger.core import ErrorCode, SubledgerError, atomic_write_bytes, canonical_json

__all__ = [
    "BACKEND_NAME",
    "METHODS",
    "MODULES",
    "LocalMlxBackend",
    "load_mlx_predictor",
    "mlx_methods",
    "probe_metal",
]

BACKEND_NAME: Final = "local-mlx"
MODULES: Final = ("mlx", "mlx_lm", "torch", "transformers", "tokenizers", "safetensors")
_INSTALL_MLX: Final = 'pip install "subledger[mlx]"'
_PROBE: Final = (
    "import mlx.core as mx, torch; "
    "print('metal' if mx.metal.is_available() and torch.backends.mps.is_available() else 'none')"
)
_PROBE_SECONDS: Final = 600  # a first import can take minutes while it is scanned


def mlx_methods(runtime: MlxRuntime) -> Mapping[str, Method]:
    """The two methods of `local-mlx`, with `lora` on `runtime`."""
    return {"embedding_head": EMBEDDING_HEAD, "lora": mlx_lora(runtime)}


METHODS: Final[Mapping[str, Method]] = mlx_methods(AppleMlxRuntime())


@functools.cache
def probe_metal() -> str | None:
    """Import MLX and PyTorch in a subprocess and say why Metal cannot run, or None. Cached.

    A negative answer is cached too: it comes from the hardware or the installed packages, which
    a running process does not see change, and each probe starts a new interpreter. So a repaired
    install needs a restart. A probe that does not finish raises, and is not cached.
    """
    done = subprocess.run(  # noqa: S603 - this interpreter and a fixed program, no shell
        [sys.executable, "-P", "-c", _PROBE],
        capture_output=True,
        text=True,
        check=False,
        timeout=_PROBE_SECONDS,
        env={**os.environ, **OFFLINE_ENV},
    )
    if done.returncode != 0:
        return f"MLX or PyTorch does not load. {_INSTALL_MLX}"
    if done.stdout.strip() != "metal":
        return "No Metal GPU. local-mlx needs an Apple silicon GPU."
    return None


def _not_ready_reason() -> str | None:
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        return "local-mlx needs macOS on Apple silicon."
    if any(importlib.util.find_spec(name) is None for name in MODULES):
        return _INSTALL_MLX
    try:
        return probe_metal()
    except (OSError, subprocess.TimeoutExpired) as err:  # not cached: the next call asks again
        return f"The Metal check did not finish ({type(err).__name__})."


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
    def status(self, handle: JobHandle) -> JobStatus:
        """As the torch backends, and a worker that Metal killed is `insufficient_vram`."""
        found = super().status(handle)
        if found.message != "worker_died":
            return found
        directory, job = self._job(handle)
        out_dir = resolve_output_dir(self._root, job.output_dir)
        if not end_killed_job(directory, out_dir, self.methods.values()):
            return found
        return found.model_copy(update={"message": NO_VRAM})

    @override
    def fetch_artifacts(self, handle: JobHandle, dest: Path) -> ArtifactManifest:
        """As the torch backends, plus the GPU, driver and cache cap that the worker recorded."""
        fetched = super().fetch_artifacts(handle, dest)
        job_dir, _ = self._job(handle)
        device = read_device(job_dir)
        cap = device.cache_limit_bytes
        capped = {} if cap is None else {"mlx_cache_limit_bytes": cap}
        manifest = fetched.model_copy(
            update={
                "gpu_name": device.gpu_name,
                "driver_version": device.driver_version,
                "trained_on": fetched.trained_on | capped,
            }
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
