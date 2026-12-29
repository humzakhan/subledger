"""`subledger-guard`: the only program the agent user may run as the store user (ADR-024).

`t2_setup` installs this file as `<prefix>/bin/subledger-guard`, behind a `#!` line that names the
store's own interpreter with `-I`. It is one file of standard library code, so it can check the
installation before it runs anything that another user could have written.

What it runs is fixed here: the commands, the environment and the protected store. It reads nothing
from the caller's environment. An argument list that is not on the allowlist is refused, and what is
on it is rebuilt as `--name=value`, so that the command line cannot read it another way.
"""

import os
import stat
import sys
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

if sys.platform != "win32":
    import pwd

__all__ = [
    "ALLOWLIST",
    "EXIT_REFUSED_ARGS",
    "EXIT_UNSAFE_INSTALL",
    "LAUNCH",
    "Host",
    "Rule",
    "Status",
    "data_dir",
    "environment",
    "main",
    "parse",
    "real_host",
    "unsafe_path",
]

# The launcher and not `-m subledger`: only the launcher knows `mcp serve`.
LAUNCH: Final = ("-I", "-m", "subledger.surfaces.launcher")
EXIT_REFUSED_ARGS: Final = 2
EXIT_UNSAFE_INSTALL: Final = 3

_PATH: Final = "/usr/bin:/bin:/usr/sbin:/sbin"
_WSL_PATH: Final = "/usr/lib/wsl/lib"  # holds `nvidia-smi` in WSL


@dataclass(frozen=True, slots=True)
class Rule:
    """What one allowed command takes."""

    values: frozenset[str]  # options that take a value
    flags: frozenset[str]
    repeatable: frozenset[str]
    least: int  # positional arguments
    most: int
    fixed: tuple[str, str] | None  # an option that must be given, with this value


def _rule(  # noqa: PLR0913 - one parameter per `Rule` column, so the table stays data
    values: str = "",
    *,
    flags: str = "",
    repeatable: str = "",
    least: int = 0,
    most: int | None = None,
    fixed: tuple[str, str] | None = None,
    project: bool = True,
) -> Rule:
    """A rule from space separated names. `project` adds `--project` and `--json`."""
    common = ("--project", "--json") if project else ("", "")
    return Rule(
        values=frozenset(f"{values} {repeatable} {common[0]}".split()),
        flags=frozenset(f"{flags} {common[1]}".split()),
        repeatable=frozenset(repeatable.split()),
        least=least,
        most=least if most is None else most,
        fixed=fixed,
    )


# The agent-safe commands. `project init`, `data import` and `model promote` are a person's steps.
ALLOWLIST: Final[Mapping[tuple[str, ...], Rule]] = {
    ("commands",): _rule(),
    ("schema",): _rule(least=1),
    ("doctor",): _rule(),
    ("preset", "list"): _rule(),
    ("model", "list"): _rule(flags="--all"),
    ("model", "fetch"): _rule(least=1),
    ("model", "champion"): _rule("--task"),
    ("hardware", "show"): _rule(),
    ("task", "new"): _rule("--recipe --name --description", repeatable="--label"),
    ("task", "plan"): _rule("--task --family"),
    ("run", "start"): _rule("--task --rung --backend --seed", repeatable="--dataset --param"),
    ("block", "list"): _rule("--shape --accepts --gives"),
    ("block", "show"): _rule(least=1),
    ("pipeline", "check"): _rule("--file"),
    ("pipeline", "run"): _rule("--file --plan-hash", flags="--background"),
    ("pipeline", "show"): _rule("--run"),
    ("pipeline", "cancel"): _rule("--run"),
    ("eval", "run"): _rule("--task --run"),
    ("eval", "report"): _rule("--run"),
    ("predict", "run"): _rule("--task --run --input --file"),
    ("data", "profile"): _rule("--task --dataset --file --mapping-file"),
    ("data", "correct"): _rule("--task --row-id --correct-output"),
    # A rehearsal only: real data, and `--resume`, which may hold real data, are a person's.
    ("data", "carve"): _rule(
        "--task --provenance --mapping-file", most=1, fixed=("--provenance", "synthetic")
    ),
    ("job", "status"): _rule(least=1),
    ("job", "wait"): _rule("--timeout-s", least=1),
    ("job", "events"): _rule("--since", flags="--follow", least=1),
    ("job", "cancel"): _rule(least=1),
    ("job", "list"): _rule("--run"),
    ("mcp", "serve"): _rule("--profile", project=False),
}

_PROFILES: Final = ("--profile=use", "--profile=research")


def _read_option(token: str, rest: Iterator[str], rule: Rule) -> tuple[str, str | None] | None:
    """Return the name and value of an option the rule allows. A flag has no value."""
    name, equals, value = token.partition("=")
    if name in rule.values:
        following = value if equals else next(rest, None)
        return None if following is None else (name, following)
    if name in rule.flags and not equals:
        return name, None
    return None


def parse(args: Sequence[str]) -> list[str] | None:
    """Return the command line to run for `args`, or None when it is not on the allowlist."""
    path = next((key for key in ALLOWLIST if tuple(args[: len(key)]) == key), None)
    if path is None:
        return None
    rule = ALLOWLIST[path]
    options: list[str] = []
    positionals: list[str] = []
    seen: dict[str, str | None] = {}
    rest = iter(args[len(path) :])
    for token in rest:
        if not token.startswith("-"):
            positionals.append(token)
            continue
        read = _read_option(token, rest, rule)
        # The command line keeps the last value of a repeated option, so only one is read.
        if read is None or (read[0] in seen and read[0] not in rule.repeatable):
            return None
        name, value = read
        seen[name] = value
        options.append(name if value is None else f"{name}={value}")
    if not rule.least <= len(positionals) <= rule.most:
        return None
    if rule.fixed is not None and seen.get(rule.fixed[0]) != rule.fixed[1]:
        return None
    if path == ("mcp", "serve") and any(option not in _PROFILES for option in options):
        return None
    return [*path, *options, *(["--", *positionals] if positionals else [])]


@dataclass(frozen=True, slots=True)
class Status:
    uid: int
    mode: int  # permission bits
    links: int  # hard links


@dataclass(frozen=True, slots=True)
class Host:
    """Every fact and effect the guard uses, so that the rules run on a fake host."""

    platform: str  # a `sys.platform` value
    euid: int
    user: Callable[[int], tuple[str, str]]  # name and home directory
    status: Callable[[Path], Status]  # follows links
    readlink: Callable[[Path], Path | None]  # None for anything but a link
    executable: Path
    guard_file: Path
    search_path: Sequence[str]  # `sys.path`
    execute: Callable[[str, list[str], Mapping[str, str]], None]


def data_dir(home: str, platform: str) -> str:
    """The per-user data directory of Subledger, which holds the bindings and protected stores."""
    base = "Library/Application Support" if platform == "darwin" else ".local/share"
    return f"{home}/{base}/subledger"


def environment(name: str, home: str, platform: str) -> dict[str, str]:
    """The whole environment of what the guard runs."""
    return {
        "HOME": home,
        "USER": name,
        "LOGNAME": name,
        "LANG": "C.UTF-8",
        "PATH": f"{_PATH}:{_WSL_PATH}" if platform == "linux" else _PATH,
        # For the workers, which are started without `-I`.
        "PYTHONNOUSERSITE": "1",
        "PYTHONSAFEPATH": "1",
        "SUBLEDGER_AGENT": "1",
        "SUBLEDGER_PROTECTED_HOME": f"{data_dir(home, platform)}/protected",
    }


def unsafe_path(host: Host) -> Path | None:
    """Return a path that another user could change, or None (REQ-001-46).

    Checked: the interpreter, the guard, every `sys.path` entry, every directory above each of
    them, and every link on the way with its own directories. The interpreter and the guard must
    also have one hard link: a second name could be in a directory where access is granted later.
    """
    entries = [Path(entry) for entry in host.search_path]
    pending = [host.executable, host.guard_file]
    pending += [entry if entry.anchor else Path.cwd() / entry for entry in entries]
    seen: set[Path] = set()
    while pending:
        node = pending.pop()
        if node in seen:
            continue
        seen.add(node)
        pending += node.parents
        try:
            status = host.status(node)
        except FileNotFoundError:
            status = None  # whoever could create it can write a parent, which is checked
        except OSError:
            return node  # what cannot be read is not trusted
        if status is not None and (
            status.uid not in (0, host.euid)
            or status.mode & (stat.S_IWGRP | stat.S_IWOTH)
            or (node in (host.executable, host.guard_file) and status.links != 1)
        ):
            return node
        target = host.readlink(node)
        if target is not None:
            pending.append(node.parent / target)
    return None


def real_host(guard_file: Path) -> Host:
    """Return the facts of this process. `OSError` on native Windows, where there is no T2."""
    if sys.platform == "win32":
        msg = "subledger-guard runs on Linux (WSL) and macOS only."
        raise OSError(msg)

    def user(uid: int) -> tuple[str, str]:
        entry = pwd.getpwuid(uid)
        return entry.pw_name, entry.pw_dir

    def status(path: Path) -> Status:
        found = path.stat()
        return Status(found.st_uid, stat.S_IMODE(found.st_mode), found.st_nlink)

    def readlink(path: Path) -> Path | None:
        return path.readlink() if path.is_symlink() else None

    def execute(path: str, argv: list[str], env: Mapping[str, str]) -> None:
        os.umask(0o022)  # the agent reads what the store user writes into `runs/`
        os.execve(path, argv, dict(env))  # noqa: S606 - a fixed program, no shell

    return Host(
        platform=sys.platform,
        euid=os.geteuid(),
        user=user,
        status=status,
        readlink=readlink,
        executable=Path(sys.executable),
        guard_file=guard_file,
        search_path=tuple(sys.path),
        execute=execute,
    )


def _refuse(code: int, message: str) -> int:
    sys.stderr.write(f"subledger-guard: {message}\n")
    return code


def main(args: Sequence[str] | None = None, host: Host | None = None) -> int:
    """Run one allowed command in place of this process. Return only when nothing was run."""
    command = parse(sys.argv[1:] if args is None else args)
    if command is None:
        # The arguments are not repeated: they may hold row text.
        return _refuse(EXIT_REFUSED_ARGS, "this argument list is not allowed for an agent.")
    host = host or real_host(Path(__file__))
    if host.euid == 0 or not host.executable.anchor:
        return _refuse(EXIT_UNSAFE_INSTALL, "it runs as the store user, by an absolute path.")
    unsafe = unsafe_path(host)
    if unsafe is not None:
        return _refuse(EXIT_UNSAFE_INSTALL, f"another user could change {unsafe}. Nothing ran.")
    name, home = host.user(host.euid)
    path = str(host.executable)
    host.execute(path, [path, *LAUNCH, *command], environment(name, home, host.platform))
    return 0


if __name__ == "__main__":
    sys.exit(main())
