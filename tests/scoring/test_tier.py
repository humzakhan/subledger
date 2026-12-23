"""When a host counts as isolated. Every host fact is injected, so this runs on any platform."""

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path

import pytest

from subledger.scoring import tier
from subledger.scoring.tier import Account, HostFacts, Status
from tests.scoring.conftest import Bench

_STORE = Path("/home/person/protected")
_PYTHON = Path("/home/person/venv/bin/python")
_REAL_PYTHON = Path("/usr/bin/python3.12")
_SITE = Path("/home/person/venv/lib/site-packages")
_OSRELEASE = Path("/proc/sys/kernel/osrelease")
_BINFMT = Path("/proc/sys/fs/binfmt_misc")
_MOUNTS = Path("/proc/self/mounts")
_AGENT = Account(uid=1001, gids=frozenset({1001}), groups=frozenset({"agent"}))
_WSL_MOUNTS = (
    "none /usr/lib/wsl/drivers 9p ro,aname=drivers;path=C:\\drivers 0 0\n/dev/sdc / ext4 rw 0 0\n"
)


@dataclass
class _Host:
    """A Linux host that satisfies every condition. A case changes one fact."""

    files: dict[Path, Status] = field(
        default_factory=lambda: {
            _STORE: Status(1000, 1000, 0o700),
            Path("/home/person"): Status(1000, 1000, 0o755),
            _REAL_PYTHON: Status(0, 0, 0o755),
            _SITE: Status(1000, 1000, 0o755),
            Path("/usr/lib"): Status(0, 0, 0o755),
            Path("/work"): Status(1000, 1000, 0o755),
        }
    )
    texts: dict[Path, str] = field(
        default_factory=lambda: {
            _OSRELEASE: "6.8.0-generic\n",
            _MOUNTS: "/dev/sda1 / ext4 rw 0 0\n",
        }
    )
    binfmt: list[str] | None = field(default_factory=lambda: ["register", "status"])  # None: absent
    links: dict[Path, Path] = field(
        default_factory=lambda: {_PYTHON: _REAL_PYTHON, Path(): Path("/work")}
    )
    account: Account = _AGENT
    groups_listed: bool = True  # False: the agent holds a gid with no group entry
    path: tuple[str, ...] = (str(_SITE), "/usr/lib/python312.zip", "")
    platform: str = "linux"
    euid: int = 1000

    def facts(self) -> HostFacts:
        def status(path: Path) -> Status:
            if path not in self.files:
                raise FileNotFoundError(str(path))
            return self.files[path]

        def uid(name: str) -> int:
            if name != "agent":
                raise KeyError(name)
            return self.account.uid

        def account(name: str) -> Account:
            uid(name)
            if not self.groups_listed:
                raise KeyError("getgrgid(): gid not found")
            return self.account

        def list_dir(path: Path) -> list[str]:
            if self.binfmt is None:
                raise FileNotFoundError(str(path))
            return self.binfmt

        return HostFacts(
            platform=self.platform,
            ruid=1000,
            euid=self.euid,
            uid=uid,
            account=account,
            status=status,
            resolve=lambda path: self.links.get(path, path),
            executable=_PYTHON,
            search_path=self.path,
            read_text=lambda path: self.texts[path],
            list_dir=list_dir,
        )


def _stamp(host: _Host, *, agent: str | None = "agent", carve: str = "complete") -> str:
    return tier.stamp(host.facts(), agent_user=agent, store_root=_STORE, carve_state=carve)


def _wsl(mounts: str = _WSL_MOUNTS, binfmt: tuple[str, ...] = ("register", "status")) -> _Host:
    release = "5.15.167.4-microsoft-standard-WSL2\n"
    return _Host(texts={_OSRELEASE: release, _MOUNTS: mounts}, binfmt=list(binfmt))


def _interpreter_directory_linked_elsewhere() -> _Host:
    """The directory of the interpreter link is itself a link, below a writable directory."""
    host = _Host()
    host.links[_PYTHON.parent] = Path("/opt/shared/bin")
    host.files[Path("/opt/shared")] = Status(0, 0, 0o777)
    return host


def _with(path: Path, status: Status) -> _Host:
    host = _Host()
    host.files[path] = status
    return host


def test_req_007_43_t2_stamp_rules(
    make_bench: Callable[..., Bench], monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-007-43: `eval run` MUST stamp `T2` only when all hold at run time: an agent user other
    than the process user; a store owned by the process user with mode 0700; the agent in none of
    `admin`, `sudo`, `wheel` and unable to write the resolved interpreter, any `sys.path` entry or a
    parent of these; and on WSL no `WSLInterop*` entry and no Windows drive mount. An unreadable
    fact counts against `T2`."""
    assert _stamp(_Host()) == "T2"
    assert _stamp(_wsl()) == "T2"
    assert _stamp(replace(_Host(), platform="darwin", texts={})) == "T2"
    # Only on WSL does an unmounted or absent binfmt_misc hide something that matters.
    assert _stamp(replace(_Host(), binfmt=[])) == "T2"
    assert _stamp(replace(_Host(), binfmt=None)) == "T2"

    assert _stamp(_Host(), carve="none") == "T0"
    assert _stamp(_Host(), agent=None) == "T1"
    assert _stamp(_Host(), agent="nobody_here") == "T1"
    assert tier.stamp(None, agent_user="agent", store_root=_STORE, carve_state="complete") == "T1"

    drive = "C:\\134 /mnt/c 9p rw,aname=drvfs;path=C:\\ 0 0\n"
    unreadable = _Host()
    del unreadable.files[_STORE]
    cases: dict[str, _Host] = {
        "native windows": replace(_Host(), platform="win32"),
        "process is the agent": replace(_Host(), account=replace(_AGENT, uid=1000)),
        "agent is root": replace(_Host(), account=replace(_AGENT, uid=0)),
        "store owner": _with(_STORE, Status(1001, 1000, 0o700)),
        "store mode": _with(_STORE, Status(1000, 1000, 0o750)),
        "store unreadable": unreadable,
        "admin": replace(_Host(), account=replace(_AGENT, groups=frozenset({"admin"}))),
        "sudo": replace(_Host(), account=replace(_AGENT, groups=frozenset({"sudo"}))),
        "wheel": replace(_Host(), account=replace(_AGENT, groups=frozenset({"wheel"}))),
        "owns interpreter": _with(_REAL_PYTHON, Status(1001, 0, 0o555)),
        "world-writable interpreter": _with(_REAL_PYTHON, Status(0, 0, 0o757)),
        "can replace interpreter link": _with(_PYTHON.parent, Status(1000, 1001, 0o775)),
        "group-writable sys.path": _with(_SITE, Status(1000, 1001, 0o775)),
        "can create a sys.path entry": _with(Path("/usr/lib"), Status(0, 0, 0o777)),
        "sys.path file": _with(Path("/usr/lib/python312.zip"), Status(1001, 0, 0o644)),
        "working directory": _with(Path("/work"), Status(0, 0, 0o777)),
        "parent of a sys.path entry": _with(_SITE.parent, Status(1000, 1001, 0o775)),
        "parent of the interpreter": _with(Path("/usr"), Status(0, 0, 0o757)),
        "interop": _wsl(binfmt=("status", "WSLInterop")),
        "late interop": _wsl(binfmt=("status", "WSLInterop-late")),
        "binfmt not mounted": _wsl(binfmt=()),
        "binfmt absent on WSL": replace(_wsl(), binfmt=None),
        "interop on any Linux": replace(_Host(), binfmt=["status", "WSLInterop"]),
        "drvfs on any Linux": replace(
            _Host(), texts={_OSRELEASE: "6.8.0-generic\n", _MOUNTS: "C: /mnt/c drvfs rw 0 0\n"}
        ),
        "real interpreter directory": _interpreter_directory_linked_elsewhere(),
        "drvfs": _wsl("C: /mnt/c drvfs rw 0 0\n"),
        "9p drive": _wsl(drive),
        "virtiofs drive": _wsl("drvfsa /mnt/c virtiofs rw 0 0\n"),
        "no mount table": _Host(texts={_OSRELEASE: "5.15-microsoft\n"}, binfmt=["status"]),
        "no kernel release": _Host(texts={}),
    }
    for name, host in cases.items():
        assert _stamp(host) == "T1", name

    # A gid with no group entry hides the agent's groups, not who the agent is.
    unlisted = replace(_Host(), groups_listed=False)
    assert _stamp(unlisted) == "T1"
    assert not tier.is_agent_principal(unlisted.facts(), "agent")
    assert tier.is_agent_principal(replace(unlisted, euid=1001).facts(), "agent")

    # `eval run` records what the stamp says.
    bench = make_bench(carved=True)
    bench.project.protected().set_agent_user("agent")
    monkeypatch.setattr(tier, "host_facts", lambda: _isolated_facts(bench))
    report = bench.evaluate().data
    assert report is not None
    assert report.tier == "T2"


def _isolated_facts(bench: Bench) -> HostFacts:
    host = _Host()
    host.files[bench.project.protected().root] = Status(1000, 1000, 0o700)
    return host.facts()
