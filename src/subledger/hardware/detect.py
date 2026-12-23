"""Find what this machine can run (SPEC-010 section 1.3).

`torch` and `mlx` are never imported: only `importlib.util.find_spec` looks for `mlx`.
Subprocesses go through the injected `run`, and a failure leaves the value unknown.
"""

import ctypes
import importlib.util
import os
import platform
import re
import subprocess
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

from pydantic import ValidationError

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.types import utc_now_iso
from subledger.hardware.profile import HardwareFacts, HardwareProfile

__all__ = ["ENV_VAR", "detect_hardware"]

ENV_VAR = "SUBLEDGER_HARDWARE"

type _Run = Callable[..., subprocess.CompletedProcess[str]]

_MIB = 1024 * 1024
_TIMEOUT_SECONDS = 5
_NVIDIA_SMI = "nvidia-smi"
_WSL_NVIDIA_SMI = "/usr/lib/wsl/lib/nvidia-smi"  # WSL does not always put it on PATH
_VRAM_QUERY = ("--query-gpu=memory.total", "--format=csv,noheader,nounits")
_MEM_TOTAL = re.compile(r"^MemTotal:\s+(\d+) kB$", re.MULTILINE)


class _MemoryStatusEx(ctypes.Structure):
    """The Win32 `MEMORYSTATUSEX` structure."""

    _fields_ = (
        ("dwLength", ctypes.c_uint32),
        ("dwMemoryLoad", ctypes.c_uint32),
        ("ullTotalPhys", ctypes.c_uint64),
        ("ullAvailPhys", ctypes.c_uint64),
        ("ullTotalPageFile", ctypes.c_uint64),
        ("ullAvailPageFile", ctypes.c_uint64),
        ("ullTotalVirtual", ctypes.c_uint64),
        ("ullAvailVirtual", ctypes.c_uint64),
        ("ullAvailExtendedVirtual", ctypes.c_uint64),
    )
    # ctypes creates these from `_fields_`; the annotations only tell pyright their type.
    dwLength: int  # noqa: N815 - Win32 name  # pyright: ignore[reportUninitializedInstanceVariable]
    ullTotalPhys: int  # noqa: N815 - Win32 name  # pyright: ignore[reportUninitializedInstanceVariable]


def _output(run: _Run, args: Sequence[str]) -> str | None:
    """The standard output of a command that exits 0, else None."""
    try:
        done = run(
            list(args),
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def _vram_mb(run: _Run, programs: Sequence[str]) -> int | None:
    """The memory of the first NVIDIA GPU, from the first program that answers."""
    for program in programs:
        lines = (_output(run, [program, *_VRAM_QUERY]) or "").split("\n")
        first = lines[0].strip()
        if first.isdecimal():
            return int(first)
    return None


def _read_meminfo() -> str:
    return Path("/proc/meminfo").read_text(encoding="ascii", errors="replace")


def _linux_ram_mb() -> int | None:
    try:
        found = _MEM_TOTAL.search(_read_meminfo())
    except OSError:
        return None
    return None if found is None else int(found[1]) // 1024


def _windows_ram_mb() -> int | None:
    windll = getattr(ctypes, "windll", None)  # only Windows has it
    if windll is None:
        return None
    status = _MemoryStatusEx()
    status.dwLength = ctypes.sizeof(status)
    if not windll.kernel32.GlobalMemoryStatusEx(ctypes.pointer(status)):
        return None
    return status.ullTotalPhys // _MIB


def _darwin_ram_mb(run: _Run) -> int | None:
    text = (_output(run, ["sysctl", "-n", "hw.memsize"]) or "").strip()
    return int(text) // _MIB if text.isdecimal() else None


def _detect(run: _Run) -> HardwareFacts:
    system = platform.system().lower()
    machine = platform.machine()
    vram_mb = None
    ready = True
    if system == "darwin":
        ram_mb = _darwin_ram_mb(run)
        accelerator = "mlx" if machine == "arm64" else "cpu"
        if accelerator == "mlx":
            ready = importlib.util.find_spec("mlx") is not None
    elif system in {"linux", "windows"}:
        linux = system == "linux"
        ram_mb = _linux_ram_mb() if linux else _windows_ram_mb()
        vram_mb = _vram_mb(run, (_NVIDIA_SMI, _WSL_NVIDIA_SMI) if linux else (_NVIDIA_SMI,))
        accelerator = "cpu" if vram_mb is None else "cuda"
    else:
        message = "This operating system is not supported: use Linux, macOS or Windows."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    return HardwareFacts.model_validate(
        {
            "os": system,
            "arch": machine,
            "accelerator": accelerator,
            "accelerator_ready": ready,
            "cpu_cores": os.cpu_count() or 1,
            "ram_mb": ram_mb or 0,
            "ram_known": ram_mb is not None,
            "vram_mb": vram_mb,
        }
    )


def _override(text: str) -> HardwareFacts:
    try:
        return HardwareFacts.model_validate_json(text, strict=True)
    except ValidationError as err:
        location = err.errors()[0]["loc"]
        field = ".".join(str(part) for part in location) or "(the JSON value)"
        message = f"{ENV_VAR} is invalid at: {field}."
        raise SubledgerError(ErrorCode.E_VALIDATION, message) from None


def detect_hardware(
    *,
    env: Mapping[str, str] = os.environ,
    run: _Run = subprocess.run,
) -> HardwareProfile:
    """Return the profile of this machine, or the one `SUBLEDGER_HARDWARE` gives."""
    text = env.get(ENV_VAR)
    facts = _detect(run) if text is None else _override(text)
    detected_at = utc_now_iso(lambda: datetime.now(UTC))
    return HardwareProfile.model_validate(facts.model_dump() | {"detected_at": detected_at})
