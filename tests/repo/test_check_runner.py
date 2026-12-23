"""REQ-001-04 and REQ-001-42: the nine jobs in order, no secret, parallel tests, no gpu tests."""

import io
import re
import sys
import tomllib
from pathlib import Path

import pytest

from tools import check

ROOT = Path(__file__).resolve().parents[2]
JOBS = ["lint", "types", "boundaries", "test", "slow", "spec", "licence", "e2e", "core-only"]
SECRET_WORDS = re.compile(r"token|secret|api[_-]?key|password|credential", re.IGNORECASE)


def _stub(name: str, exit_code: int) -> check.Job:
    return check.command_job(name, [[sys.executable, "-c", f"raise SystemExit({exit_code})"]])


def test_req_001_04_check_runner_jobs_order_and_no_secrets() -> None:
    """REQ-001-04: jobs in order, one line each, non-zero exit on failure, no secret."""
    assert [job.name for job in check.default_jobs()] == JOBS
    assert list(check.JOB_NAMES) == JOBS

    out, err = io.StringIO(), io.StringIO()
    assert check.run_jobs([_stub(name, 0) for name in JOBS], out, err) == 0
    assert out.getvalue().splitlines() == [f"{name}: pass" for name in JOBS]

    # A failing job does not stop the later jobs, and the exit code is non-zero.
    out, err = io.StringIO(), io.StringIO()
    stubs = [_stub(name, 1 if name == "boundaries" else 0) for name in JOBS]
    assert check.run_jobs(stubs, out, err) == 1
    expected = [f"{name}: {'fail' if name == 'boundaries' else 'pass'}" for name in JOBS]
    assert out.getvalue().splitlines() == expected

    # Exit 5 (pytest collected no tests) fails a job like any other non-zero exit.
    out, err = io.StringIO(), io.StringIO()
    assert check.run_jobs([_stub("slow", 5)], out, err) == 1
    assert out.getvalue().splitlines() == ["slow: fail"]

    assert SECRET_WORDS.search((ROOT / "tools" / "check.py").read_text(encoding="utf-8")) is None
    assert not (ROOT / ".github" / "workflows").exists()

    pyright = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"][
        "pyright"
    ]
    assert pyright["typeCheckingMode"] == "strict"
    assert pyright["include"] == ["src", "tools"]


def test_req_001_42_parallel_and_gpu_marker(
    monkeypatch: pytest.MonkeyPatch, pytestconfig: pytest.Config
) -> None:
    """REQ-001-42: `python -m tools.check` MUST run on Linux, native Windows and macOS, MUST run
    tests in parallel with `pytest-xdist` (MIT), and MUST exclude tests marked `gpu` unless
    `--gpu` is given."""
    commands: list[list[str]] = []

    def record(command: check.Command, log: check.Log, env: object = None) -> int:
        commands.append(list(command))
        return 0

    monkeypatch.setattr(check, "_run_command", record)

    def marker_runs(argv: list[str]) -> list[str]:
        commands.clear()
        assert check.main(argv) == 0
        runs = [command for command in commands if "pytest" in command]
        assert all(command[command.index("-n") + 1] == "auto" for command in runs)
        assert all(command[command.index("--dist") + 1] == "loadgroup" for command in runs)
        # The core-only job runs the interpreter of its own environment.
        scripts = "Scripts" if sys.platform == "win32" else "bin"
        assert Path(runs[-1][0]).parent.name == scripts
        return [command[command.index("-m", 3) + 1] for command in runs]

    assert marker_runs([]) == [
        "(not e2e and not slow) and not gpu",
        "(slow) and not gpu",
        "(e2e) and not gpu",
        "not gpu",
    ]
    assert marker_runs(["--gpu"]) == [
        "not e2e and not slow",
        "slow",
        "e2e",
        "not gpu",
    ]  # core-only never runs them

    assert any(line.startswith("gpu:") for line in pytestconfig.getini("markers"))
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert any(dep.startswith("pytest-xdist") for dep in project["dependency-groups"]["dev"])
