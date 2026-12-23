"""The torch device of a job or a prediction: repeatability, VRAM, dtype and the device lock."""

import os
import re
from pathlib import Path
from typing import Final, Literal

from subledger.backends.torch_common.ml import load_ml
from subledger.storage.binding import user_cache_dir

__all__ = [
    "CUBLAS_ENV",
    "Dtype",
    "compute_dtype",
    "device_lock_path",
    "limit_vram",
    "make_deterministic",
    "vram_cap",
]

type Dtype = Literal["bfloat16", "float16", "float32"]

# CUBLAS needs this workspace setting before CUDA starts, for a repeatable run (REQ-009-36).
CUBLAS_ENV: Final = {"CUBLAS_WORKSPACE_CONFIG": ":4096:8"}
_VRAM_LIMIT_BYTES: Final = 12 * 2**30  # REQ-009-34, also on a bigger card
_VRAM_MARGIN_BYTES: Final = 512 * 2**20  # left to the driver and to the other users of the card


def make_deterministic(device: str) -> None:
    """Make a run repeatable. Training and prediction share this setup (REQ-009-36)."""
    for name, value in CUBLAS_ENV.items():
        os.environ.setdefault(name, value)
    load_ml("torch").use_deterministic_algorithms(True, warn_only=True)


def vram_cap() -> int:
    """The bytes a job may use: 12 GiB, or what is free now less a margin, when that is smaller."""
    torch = load_ml("torch")
    free, _ = torch.cuda.mem_get_info()
    # What this process already holds is not free, but it is ours.
    available = free + torch.cuda.memory_reserved() - _VRAM_MARGIN_BYTES
    return max(0, min(_VRAM_LIMIT_BYTES, available))


def limit_vram() -> int:
    """Hold the CUDA allocator of this process to `vram_cap`. Return the cap in bytes."""
    torch = load_ml("torch")
    cap = vram_cap()
    _, total = torch.cuda.mem_get_info()
    torch.cuda.set_per_process_memory_fraction(min(1.0, cap / total), 0)
    return cap


def compute_dtype(device: str) -> Dtype:
    """`bfloat16`, or `float16` on a CUDA card without native `bfloat16` (before Ampere).

    `lora` refuses a `float16` card."""
    if device != "cuda":
        return "bfloat16"
    torch = load_ml("torch")
    native = torch.cuda.is_bf16_supported(including_emulation=False)
    return "bfloat16" if native else "float16"


def device_lock_path(device: str) -> Path:
    """The lock that lets one job at a time use a device, across this user's projects."""
    index = os.environ.get("CUDA_VISIBLE_DEVICES", "0").split(",")[0] if device == "cuda" else "0"
    index = re.sub(r"[^A-Za-z0-9_-]", "", index)  # from the environment, and now a file name
    directory = user_cache_dir("subledger") / "locks"
    directory.mkdir(parents=True, exist_ok=True)
    return directory / f"{device}-{index or 'none'}.lock"
