"""`subledger-guard`, on fake hosts. Nothing here needs a second user or a privilege."""

import os
import stat
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

import pytest

from subledger.api.catalog import COMMANDS
from tools.isolation import guard

_STORE_UID = 1001
_HOME = "/home/subledger-store"
_PYTHON = Path("/opt/subledger/venv/bin/python")
_GUARD = Path("/opt/subledger/bin/subledger-guard")
_SITE = Path("/opt/subledger/venv/lib/python3.12/site-packages")


class _Host:
    """A safe Linux installation. A case changes one fact. `runs` records what would execute."""

    def __init__(self) -> None:
        self.status: dict[Path, tuple[int, int]] = {}  # (owner, mode); unlisted: root, 0755
        self.links: dict[Path, Path] = {}
        self.hard_links: dict[Path, int] = {}  # unlisted: one
        self.missing: set[Path] = set()
        self.euid = _STORE_UID
        self.runs: list[tuple[str, list[str], dict[str, str]]] = []

    def facts(self) -> guard.Host:
        def status(path: Path) -> guard.Status:
            if path in self.missing:
                raise FileNotFoundError(str(path))
            uid, mode = self.status.get(path, (0, 0o755))
            return guard.Status(uid, mode, self.hard_links.get(path, 1))

        def readlink(path: Path) -> Path | None:
            return self.links.get(path)

        def execute(path: str, argv: list[str], env: Mapping[str, str]) -> None:
            self.runs.append((path, argv, dict(env)))

        return guard.Host(
            platform="linux",
            euid=self.euid,
            user=lambda uid: ("subledger-store", _HOME),
            status=status,
            readlink=readlink,
            executable=_PYTHON,
            guard_file=_GUARD,
            search_path=("/opt/subledger/python/lib/python312.zip", str(_SITE)),
            execute=execute,
        )


def _run(*args: str, host: _Host | None = None) -> tuple[int, _Host]:
    host = host or _Host()
    return guard.main(list(args), host.facts()), host


_ALLOWED = [
    ["commands", "--json"],
    ["schema", "report"],
    ["doctor"],
    ["preset", "list"],
    ["model", "list", "--all"],
    ["model", "fetch", "a-model"],
    ["model", "champion", "--task", "t"],
    ["hardware", "show"],
    ["task", "new", "--name", "t", "--description", "-d", "--label", "a", "--label", "b"],
    ["task", "plan", "--task", "t", "--family=auto"],
    ["run", "start", "--task", "t", "--dataset", "ds_1", "--dataset", "ds_2", "--param", "k=1"],
    ["eval", "run", "--task", "t", "--run", "run_1", "--project", "/srv/books"],
    ["eval", "report", "--run", "run_1"],
    ["predict", "run", "--task", "t", "--input", '{"a": "b"}'],
    ["data", "profile", "--task", "t", "--file", "f.csv"],
    ["data", "correct", "--task", "t", "--row-id", "row_1", "--correct-output", "{}"],
    ["data", "carve", "f.csv", "--task", "t", "--provenance", "synthetic"],
    ["job", "status", "job_1"],
    ["job", "wait", "job_1", "--timeout-s", "5"],
    ["job", "events", "job_1", "--since", "2", "--follow"],
    ["job", "cancel", "job_1"],
    ["job", "list", "--run", "run_1"],
    ["mcp", "serve"],
    ["mcp", "serve", "--profile", "research"],
]

_REFUSED = [
    [],
    ["model", "promote", "--task", "t", "--run", "run_1"],
    ["--json", "model", "promote", "--task", "t", "--run", "run_1"],
    ["data", "import", "f.csv", "--task", "t", "--provenance", "synthetic"],
    ["data", "carve", "f.csv", "--task", "t", "--provenance", "real"],
    ["data", "carve", "f.csv", "--task", "t", "--provenance=real"],
    ["data", "carve", "f.csv", "--task", "t"],
    # The command line keeps the last value of a repeated option, so a second one is refused.
    ["data", "carve", "f", "--task", "t", "--provenance", "synthetic", "--provenance", "real"],
    ["data", "carve", "--task", "t", "--provenance", "synthetic", "--resume"],
    ["data", "carve", "a", "b", "--task", "t", "--provenance", "synthetic"],
    ["project", "init", "/srv/other"],
    ["mcp", "serve", "--profile", "admin"],
    ["mcp", "serve", "--project", "/srv/books"],
    ["doctor", "--unknown"],
    ["doctor", "--", "model", "promote"],
    ["doctor", "extra"],
    ["job", "status"],
    ["job", "status", "-x"],
    ["task", "plan", "--task"],
    ["task", "plan", "--ta", "t"],
    ["predict", "run", "--task", "t", "--json=1"],
    ["python", "-c", "print()"],
    ["model"],
]


def test_req_001_36_allowlist_and_agent_mode(capsys: pytest.CaptureFixture[str]) -> None:
    """REQ-001-36: `subledger-guard` MUST set `SUBLEDGER_AGENT=1`, MUST run only the commands on
    its fixed allowlist, and MUST refuse `model promote`, a real `data carve`, `data import` and
    every other argument list without running it."""
    for args in _ALLOWED:
        code, host = _run(*args)
        assert (code, len(host.runs)) == (0, 1), args
        path, argv, env = host.runs[0]
        assert env["SUBLEDGER_AGENT"] == "1"
        assert argv[: len(guard.LAUNCH) + 1] == [path, *guard.LAUNCH], args

    for args in _REFUSED:
        code, host = _run(*args)
        assert (code, host.runs) == (guard.EXIT_REFUSED_ARGS, []), args
    # A refusal never repeats an argument, which may hold row text.
    _run("data", "import", "payee-sentinel")
    assert "payee-sentinel" not in "".join(capsys.readouterr())

    # What runs is rebuilt, so that the command line cannot read it another way.
    _, host = _run("job", "status", "job_1", "--project", "/srv/books", "--json")
    assert host.runs[0][1][4:] == [
        "job",
        "status",
        "--project=/srv/books",
        "--json",
        "--",
        "job_1",
    ]

    # The fixed allowlist names real commands and real options, and covers all but nine.
    specs = {tuple(spec.path): spec for spec in COMMANDS}
    assert set(specs) - set(guard.ALLOWLIST) == {
        ("project", "init"),
        ("data", "import"),
        ("data", "readiness"),
        ("model", "promote"),
        ("eval", "compare"),
        ("run", "batch"),
        ("replay", "run"),
        ("replay", "show"),
        ("improve", "diagnose"),
    }
    assert set(guard.ALLOWLIST) - set(specs) == {("mcp", "serve")}
    for path, rule in guard.ALLOWLIST.items():
        if path in specs:
            # The command line adds `--project` and `--json` to every command.
            known = {arg.name for arg in specs[path].args} | {"--project", "--json"}
            assert rule.values | rule.flags <= known, path


def test_req_001_45_isolated_interpreter_and_clean_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-001-45: `subledger-guard` MUST run its Python by an absolute interpreter path with
    `-I`, in a cleared environment that holds only the variables the guard defines, so a caller's
    `PATH`, `HOME`, `PYTHON*`, `LD_*` or `DYLD_*` value and a module in the caller's directory
    have no effect."""
    planted = tmp_path / "planted"
    (planted / "subledger").mkdir(parents=True)
    (planted / "subledger" / "__init__.py").write_text("raise SystemExit(99)\n", encoding="utf-8")
    hostile = {
        "PATH": str(planted),
        "HOME": str(planted),
        "PYTHONPATH": str(planted),
        "PYTHONHOME": str(planted),
        "PYTHONSTARTUP": str(planted / "x.py"),
        "LD_PRELOAD": "evil.so",
        "DYLD_INSERT_LIBRARIES": "evil.dylib",
        "SUBLEDGER_PROTECTED_HOME": str(planted),
        "SUBLEDGER_PROJECT": str(planted),
        "XDG_DATA_HOME": str(planted),
    }
    for name, value in hostile.items():
        monkeypatch.setenv(name, value)

    _, host = _run("schema", "report")
    path, argv, env = host.runs[0]
    assert path == str(_PYTHON) == argv[0]
    assert argv[1:4] == ["-I", "-m", "subledger.surfaces.launcher"]
    assert env == {
        "HOME": _HOME,
        "USER": "subledger-store",
        "LOGNAME": "subledger-store",
        "LANG": "C.UTF-8",
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin:/usr/lib/wsl/lib",
        "PYTHONNOUSERSITE": "1",
        "PYTHONSAFEPATH": "1",
        "SUBLEDGER_AGENT": "1",
        "SUBLEDGER_PROTECTED_HOME": f"{_HOME}/.local/share/subledger/protected",
    }
    mac = guard.environment("subledger-store", "/Users/subledger-store", "darwin")
    assert mac["PATH"] == "/usr/bin:/bin:/usr/sbin:/sbin"  # the WSL libraries are Linux only
    assert mac["SUBLEDGER_PROTECTED_HOME"] == (
        "/Users/subledger-store/Library/Application Support/subledger/protected"
    )

    # Run that command line for real, from the directory with the planted package.
    monkeypatch.chdir(planted)
    system = {"SYSTEMROOT": os.environ["SYSTEMROOT"]} if sys.platform == "win32" else {}
    done = subprocess.run(
        [sys.executable, *argv[1:]], env=env | system, capture_output=True, check=False
    )
    assert done.returncode == 0, done.stderr


def _writable(path: Path, mode: int = 0o775) -> _Host:
    host = _Host()
    host.status[path] = (0, mode)
    return host


def _foreign(path: Path) -> _Host:
    host = _Host()
    host.status[path] = (1000, 0o755)
    return host


def _hard_linked(path: Path) -> _Host:
    host = _Host()
    host.hard_links[path] = 2
    return host


def _linked_through_a_writable_directory() -> _Host:
    """The interpreter link passes through a directory that the final target does not name."""
    host = _writable(Path("/srv/shared"), 0o777)
    host.links[_PYTHON] = Path("/srv/shared/python")
    host.links[Path("/srv/shared/python")] = Path("/usr/bin/python3.12")
    return host


def test_req_001_46_refuses_a_writable_sys_path() -> None:
    """REQ-001-46: `subledger-guard` MUST run nothing when its interpreter, its own file, any
    `sys.path` entry or a parent directory of one is owned by a user other than the store user or
    root, is writable by group or others, or (for the interpreter and the guard file) has more
    than one hard link. The T2 setup script MUST NOT grant access recursively over a directory the
    agent can write; it sets the `tasks/` access on that directory only, with inherited entries,
    when the project is first made."""
    safe = _Host()
    safe.hard_links[_SITE] = 3  # a directory counts its subdirectories
    safe.status[_SITE] = (_STORE_UID, 0o700)  # the store user may own what it runs
    safe.missing = {Path("/opt/subledger/python/lib/python312.zip")}  # listed, never built
    assert _run("doctor", host=safe)[0] == 0

    unsafe = {
        "interpreter": _foreign(_PYTHON),
        "guard file": _writable(_GUARD, 0o757),
        "sys.path entry": _writable(_SITE),
        "parent of an entry": _writable(Path("/opt/subledger/venv/lib")),
        "parent of the guard": _foreign(Path("/opt/subledger/bin")),
        "root directory": _writable(Path("/")),
        "link chain": _linked_through_a_writable_directory(),
        "hard-linked interpreter": _hard_linked(_PYTHON),
        "hard-linked guard file": _hard_linked(_GUARD),
    }
    for name, host in unsafe.items():
        code, _ = _run("doctor", host=host)
        assert (code, host.runs) == (guard.EXIT_UNSAFE_INSTALL, []), name

    # A missing entry still has its parents checked: whoever writes one can create it.
    gone = _writable(Path("/opt/subledger/python/lib"))
    gone.missing = {Path("/opt/subledger/python/lib/python312.zip")}
    assert _run("doctor", host=gone)[0] == guard.EXIT_UNSAFE_INSTALL

    root = _Host()
    root.euid = 0  # the store user is never root
    assert _run("doctor", host=root)[0] == guard.EXIT_UNSAFE_INSTALL

    if sys.platform != "win32":  # the real host reads the real mode bits
        real = guard.real_host(Path(guard.__file__))
        found = real.status(Path(guard.__file__))
        assert (found.mode & stat.S_IRUSR, found.links) == (stat.S_IRUSR, 1)
