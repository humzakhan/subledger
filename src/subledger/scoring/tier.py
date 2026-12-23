"""The isolation tier of an evaluation and who counts as an agent (REQ-007-39, REQ-007-43).

Every host fact comes through `HostFacts`, so the rules are pure. A fact that cannot be read counts
against isolation. Native Windows has no facts and is never `T2`.
"""

import os
import stat
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal

if sys.platform != "win32":
    import grp
    import pwd

__all__ = ["Account", "HostFacts", "Status", "host_facts", "is_agent_principal", "stamp"]

_ADMIN_GROUPS: Final = frozenset({"admin", "sudo", "wheel"})
_OSRELEASE: Final = Path("/proc/sys/kernel/osrelease")
_BINFMT: Final = Path("/proc/sys/fs/binfmt_misc")
_MOUNTS: Final = Path("/proc/self/mounts")


@dataclass(frozen=True, slots=True)
class Account:
    uid: int
    gids: frozenset[int]
    groups: frozenset[str]


@dataclass(frozen=True, slots=True)
class Status:
    uid: int
    gid: int
    mode: int  # permission bits


@dataclass(frozen=True, slots=True)
class HostFacts:
    platform: str  # a `sys.platform` value
    ruid: int
    euid: int
    uid: Callable[[str], int]  # KeyError for no such user
    account: Callable[[str], Account]  # KeyError for no such user or a gid with no group entry
    status: Callable[[Path], Status]
    resolve: Callable[[Path], Path]
    executable: Path
    search_path: Sequence[str]  # `sys.path`
    read_text: Callable[[Path], str]
    list_dir: Callable[[Path], Sequence[str]]


if sys.platform != "win32":

    def _uid(name: str) -> int:
        return pwd.getpwnam(name).pw_uid

    def _account(name: str) -> Account:
        entry = pwd.getpwnam(name)
        gids = frozenset(os.getgrouplist(name, entry.pw_gid))
        groups = frozenset(grp.getgrgid(gid).gr_name for gid in gids)
        return Account(entry.pw_uid, gids, groups)


def _status(path: Path) -> Status:
    found = path.stat()
    return Status(found.st_uid, found.st_gid, stat.S_IMODE(found.st_mode))


def host_facts() -> HostFacts | None:
    """Return the facts of this process and host, or None on native Windows."""
    if sys.platform == "win32":
        return None
    return HostFacts(
        platform=sys.platform,
        ruid=os.getuid(),
        euid=os.geteuid(),
        uid=_uid,
        account=_account,
        status=_status,
        resolve=Path.resolve,
        executable=Path(sys.executable),
        search_path=tuple(sys.path),
        read_text=lambda path: path.read_text(encoding="utf-8"),
        list_dir=lambda path: [entry.name for entry in path.iterdir()],
    )


def is_agent_principal(facts: HostFacts | None, agent_user: str | None) -> bool:
    """Whether this process runs as the recorded agent user. An unreadable account says yes."""
    if facts is None or agent_user is None:
        return False
    try:
        uid = facts.uid(agent_user)  # no group lookup: a gid with no entry also raises KeyError
    except KeyError:
        return False  # no such user, so this process is not it
    except OSError:
        return True
    return uid in (facts.ruid, facts.euid)


def _can_write(agent: Account, status: Status) -> bool:
    """The owner counts as able to write, because an owner can change the mode."""
    return (
        status.uid == agent.uid
        or bool(status.mode & stat.S_IWGRP and status.gid in agent.gids)
        or bool(status.mode & stat.S_IWOTH)
    )


def _code_paths(facts: HostFacts) -> set[Path]:
    """The interpreter and every `sys.path` entry, with symlinks resolved and all their parents.

    The directory of an unresolved interpreter link counts too, as named and as resolved: whoever
    writes it swaps the link. An entry of `''` is the working directory.
    """
    link_dir = facts.executable.parent
    found = [facts.resolve(facts.executable), link_dir, facts.resolve(link_dir)]
    found += [facts.resolve(Path(entry)) for entry in facts.search_path]
    return {node for path in found for node in (path, *path.parents)}


def _writable(facts: HostFacts, agent: Account, path: Path) -> bool:
    try:
        status = facts.status(path)
    except FileNotFoundError:
        return False  # whoever could create it can write a parent, and every parent is checked
    return _can_write(agent, status)


def _windows_reachable(facts: HostFacts) -> bool:
    """Whether Windows programs or Windows drives can be reached, on any Linux host.

    A kernel need not name itself WSL, so every host is scanned. Only on WSL does an unmounted
    `binfmt_misc` count, because it hides the interop registration.
    """
    release = facts.read_text(_OSRELEASE).lower()
    on_wsl = "microsoft" in release or "wsl" in release
    try:
        formats = facts.list_dir(_BINFMT)
    except FileNotFoundError:
        formats: Sequence[str] = []
    if any(name.startswith("WSLInterop") for name in formats):
        return True
    if on_wsl and "status" not in formats:
        return True
    for line in facts.read_text(_MOUNTS).splitlines():
        source, _target, kind, options, *_rest = line.split()
        if kind == "drvfs":
            return True
        if kind in ("9p", "virtiofs") and ("drvfs" in source or "drvfs" in options):
            return True
    return False


def _isolated(facts: HostFacts, agent_user: str, store_root: Path) -> bool:
    if facts.platform not in ("linux", "darwin"):
        return False
    agent = facts.account(agent_user)
    if agent.uid in (0, facts.ruid, facts.euid) or agent.groups & _ADMIN_GROUPS:
        return False
    store = facts.status(store_root)
    if store.uid != facts.euid or store.mode != stat.S_IRWXU:
        return False
    if any(_writable(facts, agent, path) for path in _code_paths(facts)):
        return False
    return facts.platform != "linux" or not _windows_reachable(facts)


def stamp(
    facts: HostFacts | None, *, agent_user: str | None, store_root: Path, carve_state: str
) -> Literal["T0", "T1", "T2"]:
    """Return `T0` without a completed carve, `T2` when every REQ-007-43 fact holds, else `T1`."""
    if carve_state != "complete":
        return "T0"
    if facts is None or agent_user is None:
        return "T1"
    try:
        isolated = _isolated(facts, agent_user, store_root)
    except (OSError, KeyError, ValueError):
        return "T1"
    return "T2" if isolated else "T1"
