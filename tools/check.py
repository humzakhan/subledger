"""The one-command full check: `python -m tools.check` (SPEC-001 section 1.4).

GitHub Actions is disabled by owner decision. "CI" here means this runner, run on a fresh Linux VM.
It runs every job in order, each in its own subprocess, prints one line per job and exits non-zero
when any job failed. It needs no login and no network service other than the package index.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol, TextIO

__all__ = [
    "E2E_NO_TESTS_OK",
    "JOB_NAMES",
    "SLOW_NO_TESTS_OK",
    "Command",
    "Job",
    "Log",
    "command_job",
    "default_jobs",
    "main",
    "run_jobs",
]

type Command = Sequence[str]

JOB_NAMES: tuple[str, ...] = (
    "lint",
    "types",
    "boundaries",
    "test",
    "slow",
    "spec",
    "licence",
    "e2e",
    "core-only",
)

# pytest exits 5 when it collects no tests. Until S-M0-09 lands its first `slow` test (the TF-IDF
# fit), the `slow` job accepts exit 5. The integration task removes this allowance after S-M0-09.
SLOW_NO_TESTS_OK = True
# Until S-M0-13 lands its first `e2e` test (the synthetic flow), the `e2e` job accepts exit 5. The
# integration task removes this allowance after S-M0-13.
E2E_NO_TESTS_OK = True

_PYTEST_NO_TESTS = 5
_ROOT = Path(__file__).resolve().parent.parent
_FAILURE_TAIL_LINES = 400


class Log(Protocol):
    """Where a job writes its output."""

    def write(self, text: str, /) -> int: ...

    def flush(self) -> None: ...


@dataclass(frozen=True, slots=True)
class Job:
    """A named check. `run` returns True on pass and writes its own output to `log`."""

    name: str
    run: Callable[[Log], bool]


def _run_command(command: Command, log: Log, env: Mapping[str, str] | None = None) -> int:
    log.write(f"$ {' '.join(command)}\n")
    log.flush()
    done = subprocess.run(  # noqa: S603 - fixed argument lists, no shell
        list(command),
        cwd=_ROOT,
        env=None if env is None else dict(env),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    log.write(done.stdout)
    return done.returncode


def command_job(
    name: str, commands: Sequence[Command], accepted_exits: frozenset[int] = frozenset({0})
) -> Job:
    """A job that runs each command in its own subprocess. All of them must exit as accepted."""

    def run(log: Log) -> bool:
        codes = [_run_command(command, log) for command in commands]
        return all(code in accepted_exits for code in codes)

    return Job(name, run)


def _core_only(log: Log) -> bool:
    """Install without the `train` extra in a new environment and run the core-only tests."""
    scratch = Path(tempfile.mkdtemp(prefix="subledger-core-only-"))
    try:
        env = {name: value for name, value in os.environ.items() if name != "VIRTUAL_ENV"}
        env["UV_PROJECT_ENVIRONMENT"] = str(scratch / "venv")
        python = str(scratch / "venv" / "bin" / "python")
        steps: list[Command] = [
            ["uv", "sync", "--locked", "--group", "dev"],
            [python, "-c", "import subledger"],
            [python, "-m", "pytest", "tests/repo"],
        ]
        return all(_run_command(step, log, env) == 0 for step in steps)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def default_jobs() -> list[Job]:
    """The nine jobs of SPEC-001 section 1.4, in order."""
    slow_exits = frozenset({0, _PYTEST_NO_TESTS}) if SLOW_NO_TESTS_OK else frozenset({0})
    e2e_exits = frozenset({0, _PYTEST_NO_TESTS}) if E2E_NO_TESTS_OK else frozenset({0})
    py = sys.executable
    return [
        command_job(
            "lint", [[py, "-m", "ruff", "check", "."], [py, "-m", "ruff", "format", "--check", "."]]
        ),
        command_job("types", [[py, "-m", "pyright"]]),
        command_job("boundaries", [["lint-imports"]]),
        command_job("test", [[py, "-m", "pytest", "-m", "not e2e and not slow"]]),
        command_job("slow", [[py, "-m", "pytest", "-m", "slow"]], slow_exits),
        command_job("spec", [[py, "-m", "tools.spec_check"]]),
        command_job("licence", [[py, "-m", "tools.licence_scan"]]),
        command_job("e2e", [[py, "-m", "pytest", "-m", "e2e"]], e2e_exits),
        Job("core-only", _core_only),
    ]


def run_jobs(jobs: Sequence[Job], out: TextIO, err: TextIO) -> int:
    """Run every job even after a failure. Print `<name>: pass|fail`. Return 1 if any failed."""
    failed = False
    for job in jobs:
        buffer = _Buffer()
        try:
            passed = job.run(buffer)
        except OSError as problem:
            buffer.write(f"{type(problem).__name__}: {problem}\n")
            passed = False
        out.write(f"{job.name}: {'pass' if passed else 'fail'}\n")
        out.flush()
        if not passed:
            failed = True
            tail = buffer.text().splitlines()[-_FAILURE_TAIL_LINES:]
            err.write(f"--- {job.name} output (last {_FAILURE_TAIL_LINES} lines) ---\n")
            err.write("\n".join(tail) + "\n")
            err.flush()
    return 1 if failed else 0


class _Buffer:
    """A minimal text sink that keeps what a job wrote."""

    def __init__(self) -> None:
        self._parts: list[str] = []

    def write(self, text: str) -> int:
        self._parts.append(text)
        return len(text)

    def flush(self) -> None:
        return None

    def text(self) -> str:
        return "".join(self._parts)


def main() -> int:
    """Run the full check from the repository root."""
    return run_jobs(default_jobs(), sys.stdout, sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
