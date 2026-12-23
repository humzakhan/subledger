"""Hardware detection (SPEC-010 section 1.3). Platforms and subprocesses are stubbed."""

import ctypes
import json
import platform
import subprocess
import sys
from collections.abc import Sequence
from types import SimpleNamespace

import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.hardware.detect import detect_hardware
from subledger.hardware.profile import HardwareProfile

_MIB = 1024 * 1024


class _Run:
    """A stubbed `subprocess.run` that answers by the program name and records every call."""

    def __init__(self, answers: dict[str, str | int | Exception]) -> None:
        self.answers = answers
        self.calls: list[list[str]] = []

    def __call__(self, args: Sequence[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        assert kwargs["timeout"] == 5
        self.calls.append(list(args))
        answer = self.answers.get(args[0], FileNotFoundError())
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, int):
            return subprocess.CompletedProcess(list(args), answer, "", "failed")
        return subprocess.CompletedProcess(list(args), 0, answer, "")


def _platform(monkeypatch: pytest.MonkeyPatch, system: str, machine: str) -> None:
    monkeypatch.setattr(platform, "system", lambda: system)
    monkeypatch.setattr(platform, "machine", lambda: machine)


def _meminfo(monkeypatch: pytest.MonkeyPatch, kib: int) -> None:
    monkeypatch.setattr(
        "subledger.hardware.detect._read_meminfo", lambda: f"MemTotal:       {kib} kB\n"
    )


def _win32_memory(monkeypatch: pytest.MonkeyPatch, total_bytes: int) -> None:
    def fill(pointer: "ctypes._Pointer[ctypes.Structure]") -> int:
        pointer.contents.ullTotalPhys = total_bytes  # pyright: ignore[reportAttributeAccessIssue]
        return 1

    windll = SimpleNamespace(kernel32=SimpleNamespace(GlobalMemoryStatusEx=fill))
    monkeypatch.setattr(ctypes, "windll", windll, raising=False)


def test_req_010_09_current_machine_no_ml_imports() -> None:
    """REQ-010-09: `detect_hardware` MUST return a valid `HardwareProfile` on the current machine
    without importing `torch` or `mlx`, and MUST call subprocesses only through the injected
    `run`."""
    code = (
        "import subprocess, sys\n"
        "from subledger.hardware.detect import detect_hardware\n"
        "real = subprocess.run\n"
        "def forbidden(*a, **k): raise AssertionError('subprocess used outside run')\n"
        "subprocess.run = subprocess.Popen = forbidden\n"
        "calls = []\n"
        "def run(args, **kwargs):\n"
        "    calls.append(args)\n"
        "    return subprocess.CompletedProcess(args, 1, '', '')\n"
        "profile = detect_hardware(env={}, run=run)\n"
        "assert profile.cpu_cores > 0\n"
        "loaded = sorted(m for m in sys.modules if m.split('.')[0] in ('torch', 'mlx'))\n"
        "assert not loaded, loaded\n"
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr

    real = detect_hardware(env={})
    assert HardwareProfile.model_validate(real.model_dump()) == real
    assert real.os == platform.system().lower()
    assert real.ram_known
    assert real.ram_mb > 0


def test_req_010_10_platform_rules(monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-010-10: `detect_hardware` MUST apply the rules in section 1.3 for Darwin arm64, Linux
    with and without `nvidia-smi`, and Windows."""
    _platform(monkeypatch, "Darwin", "arm64")
    monkeypatch.setattr("importlib.util.find_spec", lambda name: object())
    run = _Run({"sysctl": f"{36 * 1024 * _MIB}\n"})
    mac = detect_hardware(env={}, run=run)
    assert (mac.os, mac.arch, mac.accelerator, mac.accelerator_ready) == (
        "darwin",
        "arm64",
        "mlx",
        True,
    )
    assert (mac.ram_mb, mac.ram_known, mac.vram_mb) == (36 * 1024, True, None)
    assert run.calls == [["sysctl", "-n", "hw.memsize"]]
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None)
    assert detect_hardware(env={}, run=run).accelerator_ready is False

    _platform(monkeypatch, "Linux", "x86_64")
    _meminfo(monkeypatch, 16 * 1024 * 1024)
    gpu = detect_hardware(env={}, run=_Run({"nvidia-smi": "12288\n8192\n"}))
    assert (gpu.os, gpu.accelerator, gpu.accelerator_ready, gpu.vram_mb) == (
        "linux",
        "cuda",
        True,
        12288,
    )
    assert gpu.ram_mb == 16 * 1024
    # WSL keeps `nvidia-smi` in a directory that is not always on PATH.
    wsl = detect_hardware(env={}, run=_Run({"/usr/lib/wsl/lib/nvidia-smi": "12288\n"}))
    assert wsl.accelerator == "cuda"
    cpu = detect_hardware(env={}, run=_Run({}))
    assert (cpu.accelerator, cpu.accelerator_ready, cpu.vram_mb) == ("cpu", True, None)

    _platform(monkeypatch, "Windows", "AMD64")
    _win32_memory(monkeypatch, 32 * 1024 * _MIB)
    win = detect_hardware(env={}, run=_Run({"nvidia-smi": "12288\n"}))
    assert (win.os, win.accelerator, win.vram_mb, win.ram_mb) == (
        "windows",
        "cuda",
        12288,
        32 * 1024,
    )


def test_req_010_11_failures_fall_back_to_cpu(monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-010-11: `detect_hardware` MUST NOT raise when `run` raises or exits non-zero, and MUST
    fall back to `accelerator = "cpu"`."""
    _platform(monkeypatch, "Linux", "x86_64")
    _meminfo(monkeypatch, 1024)
    failures: list[str | int | Exception] = [
        FileNotFoundError(),
        subprocess.TimeoutExpired("nvidia-smi", 5),
        PermissionError(),
        9,
        "[N/A]\n",
        "",
    ]
    for failure in failures:
        run = _Run({"nvidia-smi": failure, "/usr/lib/wsl/lib/nvidia-smi": failure})
        profile = detect_hardware(env={}, run=run)
        assert (profile.accelerator, profile.vram_mb) == ("cpu", None)

    _platform(monkeypatch, "Darwin", "arm64")
    mac = detect_hardware(env={}, run=_Run({"sysctl": 1}))
    assert (mac.ram_known, mac.ram_mb) == (False, 0)


def test_req_010_12_env_override() -> None:
    """REQ-010-12: `detect_hardware` MUST use `SUBLEDGER_HARDWARE` when set and MUST raise
    `E_VALIDATION` naming the bad field when it is invalid."""
    facts: dict[str, object] = {
        "os": "linux",
        "arch": "x86_64",
        "accelerator": "cuda",
        "accelerator_ready": True,
        "cpu_cores": 8,
        "ram_mb": 32000,
        "ram_known": True,
        "vram_mb": 12288,
    }
    run = _Run({})
    profile = detect_hardware(env={"SUBLEDGER_HARDWARE": json.dumps(facts)}, run=run)
    assert profile.model_dump(exclude={"detected_at"}) == facts
    assert run.calls == []

    cases = {
        "cpu_cores": json.dumps(facts | {"cpu_cores": "8"}),
        "accelerator": json.dumps(facts | {"accelerator": "tpu"}),
        "vram_mb": json.dumps({k: v for k, v in facts.items() if k != "vram_mb"}),
        "detected_at": json.dumps(facts | {"detected_at": "2026-12-23T00:00:00Z"}),
        "SUBLEDGER_HARDWARE": "{not json",
    }
    for field, raw in cases.items():
        with pytest.raises(SubledgerError) as caught:
            detect_hardware(env={"SUBLEDGER_HARDWARE": raw}, run=run)
        assert caught.value.code is ErrorCode.E_VALIDATION
        assert field in caught.value.message


def test_req_010_16_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-010-16: On Windows, `detect_hardware` MUST report an NVIDIA GPU and its memory from
    `nvidia-smi` and total RAM from the Win32 memory call, and `accelerator = "cpu"` when
    `nvidia-smi` is absent."""
    _platform(monkeypatch, "Windows", "AMD64")
    _win32_memory(monkeypatch, 64 * 1024 * _MIB)
    gpu = detect_hardware(env={}, run=_Run({"nvidia-smi": "12288\r\n"}))
    assert (gpu.accelerator, gpu.accelerator_ready, gpu.vram_mb) == ("cuda", True, 12288)
    assert (gpu.ram_mb, gpu.ram_known) == (64 * 1024, True)

    run = _Run({})
    cpu = detect_hardware(env={}, run=run)
    assert (cpu.accelerator, cpu.vram_mb, cpu.ram_mb) == ("cpu", None, 64 * 1024)
    assert run.calls == [
        ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"]
    ]

    monkeypatch.setattr(ctypes, "windll", None, raising=False)
    unknown = detect_hardware(env={}, run=run)
    assert (unknown.ram_mb, unknown.ram_known) == (0, False)
