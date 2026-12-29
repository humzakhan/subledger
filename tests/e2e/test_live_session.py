"""The live agent session is closed to all but the Subledger tools. No model runs here."""

import io
import json
import sys
import time
from itertools import pairwise
from pathlib import Path

from tools.agent_session.live import command, extras, follow

_TOOL = "mcp__subledger__block_list"
_INIT = {"tools": [_TOOL], "mcp_servers": [{"name": "subledger"}], "slash_commands": []}


def test_req_015_60_live_session_has_only_the_subledger_tools() -> None:
    argv = command("claude", Path("mcp.json"))
    flags = dict(pairwise(argv))
    assert (flags["--tools"], flags["--setting-sources"]) == ("", "")
    assert "--strict-mcp-config" in argv

    assert extras(_INIT) == []
    assert extras({**_INIT, "tools": [_TOOL, "Bash"]}) == ["tool Bash"]
    other = [{"name": "subledger"}, {"name": "mail"}]
    assert extras({**_INIT, "mcp_servers": other}) == ["server mail"]
    assert extras({**_INIT, "skills": ["x"]}) == ["skills x"]
    assert extras({**_INIT, "tools": []}) == ["no Subledger tool"]
    built_in = {"name": "a", "source": "a@builtin"}
    added = {"name": "b", "source": "b@market"}
    assert extras({**_INIT, "plugins": [built_in, added]}) == ["plugin b"]


def test_req_015_60_live_session_is_ended_when_it_hangs_or_is_open(tmp_path: Path) -> None:
    def run(events: list[dict[str, object]], *, hang: bool, seconds: float = 60) -> tuple[int, str]:
        text = "".join(json.dumps(event) + "\n" for event in events)
        script = f"import sys, time\nsys.stdout.write({text!r})\nsys.stdout.flush()\n"
        script += "time.sleep(300)\n" if hang else ""
        out = io.StringIO()
        return follow(
            [sys.executable, "-c", script], "goal", tmp_path, out, seconds
        ), out.getvalue()

    init: dict[str, object] = {"type": "system", "subtype": "init", **_INIT}
    code, log = run([init, {"type": "result"}], hang=False)
    assert (code, len(log.splitlines())) == (0, 2)
    assert run([{"type": "result"}], hang=False)[0] == 2  # it never listed its tools

    started = time.monotonic()
    assert run([{**init, "tools": [_TOOL, "Bash"]}], hang=True)[0] == 2  # it is not closed
    assert run([init], hang=True, seconds=5)[0] != 0  # it hangs
    assert time.monotonic() - started < 60
