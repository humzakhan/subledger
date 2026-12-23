"""The T2 setup plan. Nothing is applied: a fake runner records what `--apply` would run."""

import shlex
from pathlib import Path

import pytest

from tools.isolation import t2_setup
from tools.isolation.t2_setup import Settings, Step

_WSL_CONF = "[boot]\nsystemd=true\n\n[automount]\nenabled=true\nroot=/mnt/\n"
_GUARD = "/opt/subledger/bin/subledger-guard"
_MAC_GUARD = "/Library/Subledger/bin/subledger-guard"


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
