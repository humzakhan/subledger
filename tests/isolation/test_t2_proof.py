"""The proof that T2 holds on this host. It runs as the agent user, after the owner's setup.

    pytest tests/isolation/test_t2_proof.py -rs

It skips, with the reason, on any host or user where T2 is not set up. It reads no file of the
store: where a read could succeed it only learns that it did, and prints no name or content.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from subledger.core.errors import ErrorCode
from subledger.core.exitcodes import ExitCode
from tools.isolation import guard
from tools.isolation.t2_setup import AGENT_USER, PREFIXES, STORE_USER, Platform

if sys.platform != "win32":
    import grp
    import pwd


def _opens(path: Path) -> bool:
    """Whether this user can list or read `path`. What is there is dropped unseen."""
    try:
        if path.is_dir():
            next(path.iterdir(), None)
        else:
            path.open("rb").close()
    except (PermissionError, FileNotFoundError):
        return False
    return True


def _sudo(*command: str) -> subprocess.CompletedProcess[bytes]:
    """Run a command as the store user, without ever asking for a password."""
    return subprocess.run(
        ["sudo", "-n", "-u", STORE_USER, *command], capture_output=True, check=False, timeout=600
    )


def test_req_001_38_agent_cannot_read_holdout_or_scorer() -> None:
    """REQ-001-38: on each of Windows (WSL) and macOS, a test run as the agent user MUST fail to
    read the protected store and the installed scorer and MUST fail to promote, MUST assert that
    its uid is in none of `admin`, `sudo`, `wheel` and cannot write the guard's interpreter path,
    and on WSL MUST assert the interop and mount conditions of REQ-007-43; it MUST be skipped with
    a stated reason when T2 is not set up."""
    if sys.platform == "win32":
        pytest.skip("T2 is not set up on native Windows: run this inside WSL as the agent user.")
    platform: Platform = "macos" if sys.platform == "darwin" else "wsl"
    prefix = Path(PREFIXES[platform])
    program = prefix / "bin" / "subledger-guard"
    if not program.is_file():
        pytest.skip(f"T2 is not set up: there is no {program}.")
    me = pwd.getpwuid(os.getuid())
    if me.pw_name != AGENT_USER:
        pytest.skip(f"Run this as {AGENT_USER}: T2 is proved for the agent user only.")

    groups = {grp.getgrgid(gid).gr_name for gid in os.getgrouplist(me.pw_name, me.pw_gid)}
    assert not groups & {"admin", "sudo", "wheel"}
    assert os.getuid() != 0

    # The protected store and the binding records are below the store user's home.
    store_home = pwd.getpwnam(STORE_USER).pw_dir
    data = Path(guard.data_dir(store_home, sys.platform))
    for path in (Path(store_home), data / "protected", data / "bindings"):
        assert not _opens(path), f"the agent can open {path}"
    # The installed package holds the scorer.
    for path in (prefix / "venv", prefix / "venv" / "lib"):
        assert not _opens(path), f"the agent can open {path}"
    # `sudo` gives the guard and nothing else.
    assert _sudo("/bin/ls", store_home).returncode != 0

    # The guard runs, so its own check of the installation passed, and it refuses to promote.
    assert _sudo(str(program), "commands", "--json").returncode == 0
    refused = _sudo(str(program), "model", "promote", "--task", "t", "--run", "run_0")
    assert refused.returncode == guard.EXIT_REFUSED_ARGS
    assert b"subledger-guard" in refused.stderr
    # Without the guard the agent cannot promote either. It has no binding record, so the command
    # line refuses before the store is opened, and before the refusal of an agent session
    # (`E_APPROVAL_REQUIRED`, REQ-007-44), which only a caller that opened the store would get.
    projects = [path.parent for path in prefix.glob("projects/*/project.toml")]
    assert projects, "the setup made no project"
    for project in projects:
        promote = ("model", "promote", "--task", "t", "--run", "run_0", "--json")
        direct = subprocess.run(
            [sys.executable, "-m", "subledger", *promote, "--project", str(project)],
            capture_output=True,
            check=False,
            timeout=600,
        )
        assert direct.returncode == ExitCode.USAGE, direct.stderr
        [error] = json.loads(direct.stdout)["errors"]
        assert error["code"] == ErrorCode.E_VALIDATION
        assert "binding record" in error["message"]

    # Neither the guard nor its interpreter, nor any directory above them, can be written.
    with program.open(encoding="utf-8") as handle:
        interpreter = Path(handle.readline().removeprefix("#!").split()[0])
    for path in (program, interpreter, prefix / "python"):
        for node in (path, *path.parents):
            assert not os.access(node, os.W_OK), f"the agent can write {node}"

    if platform == "wsl":
        formats = os.listdir("/proc/sys/fs/binfmt_misc")  # noqa: PTH208 - names are enough
        assert "status" in formats  # unmounted, it would hide the interop entry
        assert not [name for name in formats if name.startswith("WSLInterop")]
        for line in Path("/proc/self/mounts").read_text(encoding="utf-8").splitlines():
            source, _target, kind, options, *_rest = line.split()
            assert kind != "drvfs", line
            assert not (kind in ("9p", "virtiofs") and "drvfs" in f"{source} {options}"), line
