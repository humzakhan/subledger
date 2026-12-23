"""What a GPU job records about its machine (REQ-009-36, REQ-007-46)."""

import platform
import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from importlib.metadata import version
from typing import Final

from subledger.backends.torch_common.ml import load_ml

__all__ = ["Environment", "record_environment"]

_LIBRARIES: Final = ("torch", "transformers", "tokenizers", "safetensors", "numpy")
_WSL_NVIDIA_SMI: Final = "/usr/lib/wsl/lib/nvidia-smi"  # WSL does not always put it on PATH
_TIMEOUT_SECONDS: Final = 10


@dataclass(frozen=True, slots=True)
class Environment:
    library_versions: dict[str, str]
    gpu_name: str | None
    driver_version: str | None


def _driver_version() -> str | None:
    program = shutil.which("nvidia-smi") or _WSL_NVIDIA_SMI
    try:
        done = subprocess.run(  # noqa: S603 - fixed arguments, no shell
            [program, "--query-gpu=driver_version", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            check=False,
            timeout=_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    lines = done.stdout.split()
    return lines[0] if done.returncode == 0 and lines else None


def record_environment(device: str, extra_libraries: Sequence[str]) -> Environment:
    """The library versions, and for `cuda` the CUDA runtime, the GPU and its driver."""
    versions = {"python": platform.python_version()}
    versions |= {name: version(name) for name in (*_LIBRARIES, *extra_libraries)}
    if device != "cuda":
        return Environment(versions, None, None)
    torch = load_ml("torch")
    versions["cuda"] = str(torch.version.cuda)
    return Environment(versions, str(torch.cuda.get_device_name(0)), _driver_version())
