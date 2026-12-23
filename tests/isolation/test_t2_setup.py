"""The T2 setup plan. Nothing is applied: a fake runner records what `--apply` would run."""

import shlex
import subprocess
from collections.abc import Sequence
from pathlib import Path

import pytest

from tools.isolation import t2_setup
from tools.isolation.t2_setup import Settings, Step

_WSL_CONF = "[boot]\nsystemd=true\n\n[automount]\nenabled=true\nroot=/mnt/\n"
_GUARD = "/opt/subledger/bin/subledger-guard"
_MAC_GUARD = "/Library/Subledger/bin/subledger-guard"
_AGENTS = ("subledger-agent", "subledger-store")
# As `sudo -l -U` prints it, with a long rule wrapped.
_LISTING = f"""Matching Defaults entries for subledger-agent on host:
    env_reset, secure_path=/usr/sbin\\:/usr/bin

User subledger-agent may run the following commands on host:
    (subledger-store) NOPASSWD:
        {_GUARD}
"""


def _settings(platform: t2_setup.Platform) -> Settings:
    return Settings(
        platform=platform,
        uv="/usr/local/bin/uv",
        wheel="/srv/build/subledger.whl",
        requirements="/srv/build/requirements.txt",
        project="books",
        wsl_conf=_WSL_CONF if platform == "wsl" else "",
    )


def _text(steps: tuple[Step, ...]) -> str:
    return "\n".join(f"{shlex.join(step.argv)}\n{step.stdin or ''}" for step in steps)


def _sudoers(steps: tuple[Step, ...]) -> str:
    [content] = [
        step.stdin for step in steps if step.argv[-1].endswith("sudoers.new") and step.stdin
    ]
    return content


def _rules(content: str) -> list[str]:
    lines = content.splitlines()
    return [line for line in lines if line and not line.startswith(("#", "Defaults"))]


def _argvs(steps: tuple[Step, ...]) -> list[str]:
    return [shlex.join(step.argv) for step in steps]


def _check_tasks_grant(steps: tuple[Step, ...], grants: list[tuple[str, ...]]) -> None:
    """The grant is on `tasks` alone, and is left out once the project exists."""
    tasks = grants[0][-1]
    granted = [step for step in steps if step.argv[0] == "setfacl" or "+a" in step.argv]
    assert [step.argv for step in granted] == grants
    [init] = [step for step in steps if "init" in step.argv]
    assert init.skip_if == ("test", "-f", f"{tasks.removesuffix('/tasks')}/project.toml")
    for step in granted:
        assert step.skip_if == init.skip_if
        assert steps.index(step) < steps.index(init)  # so that a stopped first run grants again
    # A second `chmod` of `tasks` would take the agent's access away.
    [made] = [step for step in steps if step.argv[0] == "install" and step.argv[-1] == tasks]
    assert made.skip_if == init.skip_if
    assert not [step for step in steps if "-R" in step.argv and "/projects" in " ".join(step.argv)]


def _apply(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    listing: str,
    *,
    project_exists: bool = False,
) -> tuple[int, list[tuple[str, ...]]]:
    """`--apply` with every command faked. Return the exit code and the command lines."""
    ran: list[tuple[str, ...]] = []

    def fake(argv: Sequence[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        ran.append(tuple(argv))
        missing = argv[0] == "test" and not project_exists
        return subprocess.CompletedProcess(argv, int(missing), listing if "-l" in argv else "")

    monkeypatch.setattr("subprocess.run", fake)
    monkeypatch.setattr("os.umask", lambda _mask: 0o022)
    args = ["--platform", "wsl", "--uv", "/u", "--wheel", "/w.whl", "--requirements", "/r.txt"]
    conf = tmp_path / "wsl.conf"
    return t2_setup.main([*args, "--apply"], wsl_conf=conf, host=("linux", 0)), ran


def test_req_001_34_wsl_setup_plan(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """REQ-001-34: on Windows, the T2 setup script MUST create a store user and a dedicated agent
    user without administrator rights (in none of `admin`, `sudo`, `wheel`) in one WSL2 distro,
    set `[interop] enabled = false`, `appendWindowsPath = false` and `[automount] enabled = false`,
    and give the agent user a `sudo` rule for `subledger-guard` as the store user and no other."""
    steps = t2_setup.plan(_settings("wsl"))
    argvs = _argvs(steps)
    for user in ("subledger-store", "subledger-agent"):
        [create] = [line for line in argvs if "useradd" in line and line.endswith(user)]
        assert "-G" not in create.split()
        assert any(t2_setup.ADMIN_GROUPS in line and user in line for line in argvs)
    assert _rules(_sudoers(steps)) == [f"subledger-agent ALL=(subledger-store) NOPASSWD: {_GUARD}"]
    assert "visudo -cf /opt/subledger/sudoers.new" in argvs
    tasks = "/opt/subledger/projects/books/tasks"
    _check_tasks_grant(
        steps,
        [("setfacl", "-m", f"u:{u}:rwX", "-m", f"d:u:{u}:rwX", tasks) for u in _AGENTS],
    )

    [conf] = [step.stdin for step in steps if step.argv == ("tee", "/etc/wsl.conf")]
    assert conf is not None
    assert t2_setup.parse_ini(conf) == {
        "boot": {"systemd": "true"},
        "automount": {"enabled": "false", "root": "/mnt/"},
        "interop": {"enabled": "false", "appendWindowsPath": "false"},
    }

    # The guard is installed behind the store's interpreter, and the store records the agent.
    [installed] = [step.stdin for step in steps if step.argv == ("tee", _GUARD)]
    assert installed is not None
    assert installed.startswith("#!/opt/subledger/venv/bin/python -I\n")
    assert "set_agent_user" in _text(steps)

    # Without `--apply` the plan is printed and nothing runs.
    conf_file = tmp_path / "wsl.conf"
    conf_file.write_text(_WSL_CONF, encoding="utf-8")
    ran: list[Step] = []
    args = ["--platform", "wsl", "--uv", "/u", "--wheel", "/w.whl", "--requirements", "/r.txt"]
    assert t2_setup.main(args, run=ran.append, wsl_conf=conf_file) == 0
    assert ran == []
    assert "useradd" in capsys.readouterr().out
    assert conf_file.read_text(encoding="utf-8") == _WSL_CONF

    # `--apply` runs the same steps in order, as root on the named platform only.
    apply = [*args, "--apply"]
    assert t2_setup.main(apply, run=ran.append, wsl_conf=conf_file, host=("linux", 1000)) != 0
    assert t2_setup.main(apply, run=ran.append, wsl_conf=conf_file, host=("darwin", 0)) != 0
    assert ran == []
    assert t2_setup.main(apply, run=ran.append, wsl_conf=conf_file, host=("linux", 0)) == 0
    assert ran == list(t2_setup.plan(Settings("wsl", "/u", "/w.whl", "/r.txt", "books", _WSL_CONF)))


def _records(ran: list[tuple[str, ...]]) -> bool:
    """Whether the store was told the agent user, which is what the T2 stamp needs."""
    return any("set_agent_user" in " ".join(argv) for argv in ran)


def test_req_001_34_apply_stops_when_the_agent_has_another_rule(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """REQ-001-34: the agent user gets a `sudo` rule for `subledger-guard` as the store user and
    no other, so `--apply` stops when `sudo -l` lists anything else."""
    code, ran = _apply(monkeypatch, tmp_path, _LISTING)
    assert (code, ran[-1], _records(ran)) == (0, ("tee", "/etc/wsl.conf"), True)

    others = (
        f"{_LISTING}    (ALL : ALL) ALL\n",
        _LISTING.replace(_GUARD, f"{_GUARD}, /bin/ls"),
        _LISTING.replace("(subledger-store)", "(root)"),
        "User subledger-agent is not allowed to run sudo on host.\n",
    )
    for listing in others:
        capsys.readouterr()
        code, ran = _apply(monkeypatch, tmp_path, listing)
        assert code == 1, listing
        assert ran[-1][-4:] == ("sudo", "-l", "-U", "subledger-agent")  # nothing ran after it
        assert not _records(ran)  # so a stopped setup cannot stamp T2
        assert "Stopped at" in capsys.readouterr().err


def test_req_001_34_a_second_apply_grants_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """REQ-001-34, -46: the `tasks/` access is set when the project is first made, and not again."""
    for project_exists, grants in ((False, 2), (True, 0)):
        code, ran = _apply(monkeypatch, tmp_path, _LISTING, project_exists=project_exists)
        assert code == 0
        assert len([argv for argv in ran if argv[0] == "setfacl"]) == grants


def test_req_001_34_a_broken_wsl_conf_is_a_usage_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """REQ-001-34: the script sets the `wsl.conf` keys, so a file it cannot parse, with a key
    before any section, is a usage error and nothing runs."""
    conf = tmp_path / "wsl.conf"
    conf.write_text("systemd=true\n", encoding="utf-8")
    args = ["--platform", "wsl", "--uv", "/u", "--wheel", "/w.whl", "--requirements", "/r.txt"]
    ran: list[Step] = []
    for extra in ([], ["--apply"]):
        with pytest.raises(SystemExit) as stopped:
            t2_setup.main([*args, *extra], run=ran.append, wsl_conf=conf, host=("linux", 0))
        assert stopped.value.code == 2
        assert "does not parse" in capsys.readouterr().err
    assert ran == []


def test_req_001_35_macos_setup_plan() -> None:
    """REQ-001-35: on macOS, the T2 setup script MUST create a separate store account and a
    dedicated agent account without administrator rights (in none of `admin`, `sudo`, `wheel`),
    with the same single `sudo` rule, and the protected home, binding records and installed
    package of the store account MUST be mode 0700."""
    steps = t2_setup.plan(_settings("macos"))
    argvs = _argvs(steps)
    for user in ("subledger-store", "subledger-agent"):
        [create] = [line for line in argvs if f"sysadminctl -addUser {user} " in line]
        assert "-admin" not in create.split()
        assert any(t2_setup.ADMIN_GROUPS in line and user in line for line in argvs)
    assert _rules(_sudoers(steps)) == [
        f"subledger-agent ALL=(subledger-store) NOPASSWD: {_MAC_GUARD}"
    ]
    assert "wsl.conf" not in _text(steps)
    acl = (
        "allow list,add_file,search,add_subdirectory,delete_child,delete,read,write,append,"
        "readattr,writeattr,file_inherit,directory_inherit"
    )
    tasks = "/Library/Subledger/projects/books/tasks"
    _check_tasks_grant(steps, [("chmod", "+a", f"user:{u} {acl}", tasks) for u in _AGENTS])

    data = "/Users/subledger-store/Library/Application Support/subledger"
    private = next(
        step for step in steps if step.argv[0] == "sudo" and f"{data}/protected" in step.argv
    )
    assert "chmod 700" in " ".join(private.argv)
    assert {"/Users/subledger-store", data, f"{data}/protected", f"{data}/bindings"} <= set(
        private.argv
    )
    assert "chmod -R go-rwx /Library/Subledger/venv" in argvs


def test_req_001_47_no_setenv_rule() -> None:
    """REQ-001-47: every `sudo` rule the T2 setup script writes MUST keep `env_reset`, and MUST
    NOT hold `SETENV`, `env_keep` or `!env_reset`."""
    platforms: tuple[t2_setup.Platform, ...] = ("wsl", "macos")
    for platform in platforms:
        content = _sudoers(t2_setup.plan(_settings(platform)))
        assert "Defaults:subledger-agent env_reset\n" in content
        for forbidden in ("setenv", "env_keep", "!env_reset"):
            assert forbidden not in content.lower()
        assert len(_rules(content)) == 1
