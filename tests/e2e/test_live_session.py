"""The live agent session is closed to all but the Subledger tools. No model runs here."""

from itertools import pairwise
from pathlib import Path

from tools.agent_session.live import command, extras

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
