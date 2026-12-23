"""The one-time T2 setup for Windows (inside WSL2) and macOS (ADR-024).

It prints its plan and changes nothing without `--apply`. The owner reads the plan, then applies it
as root; no agent does. It is standard library code and needs Python 3.12.

Before the first run, build what it installs, from the repository:

    uv build --wheel
    uv export --frozen --no-dev --no-emit-project --extra mcp --extra train -o requirements.txt

Then print the plan, and apply it from the repository root (in the distro, on Windows):

    python -m tools.isolation.t2_setup --platform wsl --uv /path/to/uv
        --wheel /path/to/subledger.whl --requirements /path/to/requirements.txt
    sudo "$(uv python find 3.12)" -m tools.isolation.t2_setup <the same options> --apply

`--apply` may be run again, to install a new wheel or to add a project with `--project`.
"""

import argparse
import configparser
import os
import re
import shlex
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal, override

from tools.isolation import guard

__all__ = [
    "ADMIN_GROUPS",
    "AGENT_USER",
    "PREFIXES",
    "STORE_USER",
    "Platform",
    "Settings",
    "Step",
    "main",
    "parse_ini",
    "plan",
]

type Platform = Literal["wsl", "macos"]

STORE_USER: Final = "subledger-store"
AGENT_USER: Final = "subledger-agent"
ADMIN_GROUPS: Final = "admin|sudo|wheel"
# Every directory above each is owned by root, which the guard checks (REQ-001-46).
PREFIXES: Final[dict[Platform, str]] = {"wsl": "/opt/subledger", "macos": "/Library/Subledger"}

_SYS_PLATFORM: Final[dict[Platform, str]] = {"wsl": "linux", "macos": "darwin"}
_HOMES: Final[dict[Platform, str]] = {"wsl": "/home", "macos": "/Users"}
_SUDOERS: Final = "/etc/sudoers.d/subledger-guard"
_WSL_CONF: Final = "/etc/wsl.conf"
_WSL_SETTINGS: Final = (
    ("interop", "enabled", "false"),
    ("interop", "appendWindowsPath", "false"),
    ("automount", "enabled", "false"),
)
_MAC_ACL: Final = (
    "allow list,add_file,search,add_subdirectory,delete_child,delete,read,write,append,"
    "readattr,writeattr,file_inherit,directory_inherit"
)
_RECORD_AGENT: Final = (
    "import sys; from pathlib import Path; from subledger.storage.project import Project; "
    "Project.open(Path(sys.argv[1])).protected().set_agent_user(sys.argv[2])"
)
_PROJECT_NAME: Final = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


@dataclass(frozen=True, slots=True)
class Settings:
    platform: Platform
    uv: str  # absolute paths
    wheel: str
    requirements: str  # exported from `uv.lock`, with hashes
    project: str  # the directory name under `<prefix>/projects`
    wsl_conf: str  # the present `/etc/wsl.conf`, empty on macOS


@dataclass(frozen=True, slots=True)
class Step:
    why: str
    argv: tuple[str, ...]
    stdin: str | None = None
    skip_if: tuple[str, ...] | None = None  # the step is left out when this command succeeds
    only_rule: str | None = None  # `argv` lists `sudo` rules, and must list this one alone


class _Ini(configparser.ConfigParser):
    """Keeps the case of keys, such as `appendWindowsPath`."""

    @override
    def optionxform(self, optionstr: str) -> str:
        return optionstr


def parse_ini(text: str) -> dict[str, dict[str, str]]:
    """Return the sections of an INI file such as `wsl.conf`."""
    parser = _Ini(interpolation=None, strict=False)
    parser.read_string(text)
    return {name: dict(parser.items(name)) for name in parser.sections()}


def _merged_wsl_conf(existing: str) -> str:
    """`existing` with interop and drive mounts off. Other settings stay; comments do not."""
    sections = parse_ini(existing)
    for section, key, value in _WSL_SETTINGS:
        name = next((found for found in sections if found.lower() == section), section)
        keys = sections.setdefault(name, {})
        for old in [found for found in keys if found.lower() == key.lower()]:
            del keys[old]
        keys[key] = value
    blocks = [
        "".join([f"[{name}]\n", *(f"{key}={value}\n" for key, value in keys.items())])
        for name, keys in sections.items()
    ]
    return "\n".join(blocks)


def _sh(why: str, script: str, *args: str) -> Step:
    return Step(why, ("sh", "-c", script, *(("sh", *args) if args else ())))


def _account_steps(settings: Settings) -> list[Step]:
    steps: list[Step] = []
    for user in (STORE_USER, AGENT_USER):
        home = f"{_HOMES[settings.platform]}/{user}"
        exists = ("id", "-u", user)
        if settings.platform == "wsl":
            create = ("useradd", "--create-home", "--home-dir", home, "--shell", "/bin/bash", user)
            steps.append(Step(f"Create {user}, in no extra group.", create, skip_if=exists))
        else:
            create = ("sysadminctl", "-addUser", user, "-fullName", user, "-shell", "/bin/zsh")
            create += ("-home", home, "-password", "-")
            why = f"Create {user} as a standard account. It asks for a new password."
            steps.append(Step(why, create, skip_if=exists))
            steps.append(Step("Make its home.", ("createhomedir", "-c", "-u", user)))
        steps.append(
            _sh(
                f"Stop unless {user} has no administrator group.",
                f'! id -nG {user} | tr " " "\\n" | grep -qxE "{ADMIN_GROUPS}"',
            )
        )
        steps.append(
            _sh(
                f"Stop unless the home of {user} is {home}.",
                f'test "$(eval echo ~{user})" = {home}',
            )
        )
    return steps


def _install_steps(settings: Settings) -> list[Step]:
    """The interpreter, the package and the guard."""
    prefix = PREFIXES[settings.platform]
    venv = f"{prefix}/venv"
    python = f"{venv}/bin/python"
    program = f"{prefix}/bin/subledger-guard"
    env = ("env", f"UV_PYTHON_INSTALL_DIR={prefix}/python", f"UV_CACHE_DIR={prefix}/cache")
    pip = (*env, settings.uv, "pip", "install", "--python", python, "--link-mode", "copy")
    source = Path(guard.__file__).read_text(encoding="utf-8")
    directories = (prefix, f"{prefix}/bin", f"{prefix}/projects")
    managed = ("--python-preference", "only-managed", "--python", "3.12")
    make_venv = ("venv", "--allow-existing", *managed)
    return [
        Step(
            "Make the directories, owned by root.",
            ("install", "-d", "-m", "0755", "-o", "0", "-g", "0", *directories),
        ),
        Step(
            "Install a Python that only root can write.",
            (*env, settings.uv, "python", "install", "--no-bin", "3.12"),
        ),
        Step("Make the environment of the store user.", (*env, settings.uv, *make_venv, venv)),
        Step(
            "Install the locked dependencies.",
            (*pip, "--require-hashes", "--requirements", settings.requirements),
        ),
        Step("Install Subledger.", (*pip, "--no-deps", "--reinstall", settings.wheel)),
        Step("Drop the download cache.", ("rm", "-rf", f"{prefix}/cache")),
        Step("Only root writes the interpreter.", ("chmod", "-R", "go-w", f"{prefix}/python")),
        Step("The store user owns the package.", ("chown", "-R", STORE_USER, venv)),
        Step("No one else reads the package.", ("chmod", "-R", "go-rwx", venv)),
        Step(
            "Install the guard behind the store's interpreter.",
            ("tee", program),
            stdin=f"#!{python} -I\n{source}",
        ),
        Step("Root owns the guard.", ("chown", "0:0", program)),
        Step("Everyone may read it, only root may write it.", ("chmod", "755", program)),
    ]


def _as_store(settings: Settings) -> tuple[str, ...]:
    """Run what follows as the store user, in an empty environment."""
    home = f"{_HOMES[settings.platform]}/{STORE_USER}"
    return ("sudo", "-u", STORE_USER, "env", "-i", f"HOME={home}")


def _store_python(settings: Settings) -> tuple[str, ...]:
    return (*_as_store(settings), f"{PREFIXES[settings.platform]}/venv/bin/python", "-I")


def _project_steps(settings: Settings) -> list[Step]:
    """The private directories of the store user and one project."""
    prefix = PREFIXES[settings.platform]
    home = f"{_HOMES[settings.platform]}/{STORE_USER}"
    data = guard.data_dir(home, _SYS_PLATFORM[settings.platform])
    project = f"{prefix}/projects/{settings.project}"
    as_store = _as_store(settings)
    python = _store_python(settings)
    private = (home, data, f"{data}/protected", f"{data}/bindings")
    tasks = f"{project}/tasks"
    made = ("test", "-f", f"{project}/project.toml")  # the project is there already
    steps = [
        Step(
            "The protected home and the binding records are mode 0700.",
            (*as_store, "sh", "-c", 'umask 077; mkdir -p "$@" && chmod 700 "$@"', "sh", *private),
        ),
        Step(
            "Make the project directory, which the agent may read.",
            ("install", "-d", "-m", "0755", "-o", STORE_USER, project),
        ),
        Step(
            "Make its tasks directory.",
            ("install", "-d", "-m", "0755", "-o", STORE_USER, tasks),
            skip_if=made,
        ),
    ]
    # Only here, on the empty directory and before the project is made. The agent can write below
    # `tasks`, so a grant that walks it, or comes again later, could reach a file linked in there.
    for user in (AGENT_USER, STORE_USER):
        why = f"{user} may write every task file, whoever makes it."
        if settings.platform == "wsl":
            entry = f"u:{user}:rwX"
            grant = ("setfacl", "-m", entry, "-m", f"d:{entry}", tasks)
        else:
            grant = ("chmod", "+a", f"user:{user} {_MAC_ACL}", tasks)
        steps.append(Step(why, grant, skip_if=made))
    steps += [
        Step(
            "Make the project.",
            (*python, "-m", "subledger", "project", "init", project),
            skip_if=made,
        ),
        Step(
            "The agent reads neither the data nor the job logs.",
            ("chmod", "700", f"{project}/data", f"{project}/.subledger"),
        ),
    ]
    return steps


def _sudo_steps(settings: Settings) -> list[Step]:
    """The one `sudo` rule, checked before it is put in place."""
    prefix = PREFIXES[settings.platform]
    new = f"{prefix}/sudoers.new"
    granted = f"({STORE_USER}) NOPASSWD: {prefix}/bin/subledger-guard"
    rule = f"{AGENT_USER} ALL={granted}"
    content = (
        "# Written by the Subledger T2 setup. The agent user runs the guard as the store user.\n"
        f"Defaults:{AGENT_USER} env_reset\n"
        f"{rule}\n"
    )
    return [
        Step("Write the sudo rule aside.", ("tee", new), stdin=content),
        Step("Root owns it.", ("chown", "0:0", new)),
        Step("Read only, as sudo requires.", ("chmod", "440", new)),
        Step("Stop unless it parses.", ("visudo", "-cf", new)),
        Step("Put it in place.", ("mv", new, _SUDOERS)),
        Step(
            "Stop unless sudo lists the guard, and no other command, for the agent.",
            ("env", "LC_ALL=C", "sudo", "-l", "-U", AGENT_USER),
            only_rule=granted,
        ),
    ]


def _record_step(settings: Settings) -> Step:
    """The stamp of T2, so it follows the check of the agent's `sudo` rules."""
    project = f"{PREFIXES[settings.platform]}/projects/{settings.project}"
    return Step(
        "Record the agent user, which the T2 stamp needs.",
        (*_store_python(settings), "-c", _RECORD_AGENT, project, AGENT_USER),
    )


def plan(settings: Settings) -> tuple[Step, ...]:
    """Every step of the setup, in order."""
    if settings.platform == "wsl":
        checks = [
            Step(
                "Stop unless this is WSL.",
                ("grep", "-qi", "microsoft", "/proc/sys/kernel/osrelease"),
            ),
            _sh("Stop unless `setfacl` is there (package `acl`).", "command -v setfacl"),
        ]
    else:
        include = "^[#@]includedir /private/etc/sudoers.d"
        checks = [
            Step("Stop unless sudo reads sudoers.d.", ("grep", "-Eq", include, "/etc/sudoers"))
        ]
    steps = [*checks, *_account_steps(settings), *_install_steps(settings)]
    steps += [*_project_steps(settings), *_sudo_steps(settings), _record_step(settings)]
    if settings.platform == "wsl":
        backup = f"{_WSL_CONF}.before-subledger"
        keep = f"test ! -f {_WSL_CONF} || test -e {backup} || cp {_WSL_CONF} {backup}"
        steps += [
            _sh("Keep the present settings.", keep),
            Step(
                "Turn off Windows interop and drive mounts, from the next start of the distro.",
                ("tee", _WSL_CONF),
                stdin=_merged_wsl_conf(settings.wsl_conf),
            ),
        ]
    return tuple(steps)


def _render(steps: Sequence[Step]) -> str:
    blocks: list[str] = []
    for step in steps:
        lines = [f"# {step.why}"]
        if step.skip_if is not None:
            lines.append(f"# Left out when this succeeds: {shlex.join(step.skip_if)}")
        command = shlex.join(step.argv)
        if step.stdin is not None:
            command = f"{command} <<'SUBLEDGER_EOF'\n{step.stdin}SUBLEDGER_EOF"
        blocks.append("\n".join([*lines, command]))
    return "\n\n".join(blocks) + "\n"


_AFTER: Final[dict[Platform, str]] = {
    "wsl": (
        "After --apply, run `wsl --terminate <distro>` in Windows so the settings take effect. "
        f"Start the agent with `wsl -d <distro> -u {AGENT_USER}`."
    ),
    "macos": f"After --apply, log in as {AGENT_USER} and start the agent there.",
}


def _listed_rules(listing: str) -> str:
    """The rules in the output of `sudo -l`, without its line wrapping."""
    parts = re.split(r"may\s+run\s+the\s+following\s+commands\s+on\s+\S+:", listing)
    _before, *after = parts
    return " ".join(after[0].split()) if len(after) == 1 else ""


def _execute(step: Step) -> None:
    """Run one step. `CalledProcessError` when it fails."""
    if step.skip_if is not None:
        found = subprocess.run(step.skip_if, capture_output=True, check=False)  # noqa: S603
        if found.returncode == 0:
            return
    if step.only_rule is not None:
        shown = subprocess.run(  # noqa: S603
            step.argv, capture_output=True, encoding="utf-8", check=True
        )
        sys.stdout.write(shown.stdout)
        if _listed_rules(shown.stdout) != step.only_rule:
            raise subprocess.CalledProcessError(1, step.argv)
        return
    subprocess.run(  # noqa: S603 - a fixed plan, no shell but the fixed `sh -c` scripts
        step.argv,
        input=step.stdin,
        encoding="utf-8",
        stdout=None if step.stdin is None else subprocess.DEVNULL,  # `tee` would echo it
        check=True,
    )


def _this_host() -> tuple[str, int]:
    """The platform and the effective user id. Native Windows has no user id."""
    return sys.platform, -1 if sys.platform == "win32" else os.geteuid()


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m tools.isolation.t2_setup")
    parser.add_argument("--platform", required=True, choices=["wsl", "macos"])
    parser.add_argument("--uv", required=True, help="absolute path of uv")
    parser.add_argument("--wheel", required=True, help="absolute path of the Subledger wheel")
    parser.add_argument("--requirements", required=True, help="absolute path, with hashes")
    parser.add_argument("--project", default="books", help="name of the project directory")
    parser.add_argument("--apply", action="store_true", help="run the plan, as root")
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    run: Callable[[Step], None] = _execute,
    wsl_conf: Path = Path(_WSL_CONF),
    host: tuple[str, int] | None = None,
) -> int:
    """Print the plan, or run it with `--apply`. `run`, `wsl_conf` and `host` are test seams."""
    parser = _parser()
    args = parser.parse_args(argv)
    if not all(path.startswith("/") for path in (args.uv, args.wheel, args.requirements)):
        parser.error("--uv, --wheel and --requirements are absolute paths")
    if _PROJECT_NAME.fullmatch(args.project) is None:
        parser.error("--project is one plain directory name")
    platform: Platform = "wsl" if args.platform == "wsl" else "macos"
    present = (
        wsl_conf.read_text(encoding="utf-8") if platform == "wsl" and wsl_conf.is_file() else ""
    )
    settings = Settings(platform, args.uv, args.wheel, args.requirements, args.project, present)
    try:
        steps = plan(settings)
    except configparser.Error as error:
        parser.error(f"{wsl_conf} does not parse: {error}")
    if not args.apply:
        sys.stdout.write(f"{_render(steps)}\n# Nothing was changed. {_AFTER[platform]}\n")
        return 0
    if (host or _this_host()) != (_SYS_PLATFORM[platform], 0):
        sys.stderr.write(f"--apply for {platform} runs as root on that system. Nothing ran.\n")
        return 2
    if run is _execute:
        os.umask(0o022)  # nothing installed is writable by group or others
    for step in steps:
        sys.stdout.write(f"# {step.why}\n")
        sys.stdout.flush()
        try:
            run(step)
        except (OSError, subprocess.CalledProcessError):
            sys.stderr.write(f"Stopped at: {step.why}\n{shlex.join(step.argv)}\n")
            return 1
    sys.stdout.write(f"{_AFTER[platform]}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
