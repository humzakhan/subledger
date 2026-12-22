"""REQ-001-04: the check runner runs the nine jobs in order, reports each and uses no secret."""

import io
import re
import sys
import tomllib
from pathlib import Path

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

    # Exit 5 (no tests collected) is accepted only where a constant says so.
    allowed = check.command_job(
        "slow", [[sys.executable, "-c", "raise SystemExit(5)"]], frozenset({0, 5})
    )
    out, err = io.StringIO(), io.StringIO()
    assert check.run_jobs([allowed, _stub("test", 5)], out, err) == 1
    assert out.getvalue().splitlines() == ["slow: pass", "test: fail"]

    assert SECRET_WORDS.search((ROOT / "tools" / "check.py").read_text(encoding="utf-8")) is None
    assert not (ROOT / ".github" / "workflows").exists()

    pyright = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"][
        "pyright"
    ]
    assert pyright["typeCheckingMode"] == "strict"
    assert pyright["include"] == ["src", "tools"]
