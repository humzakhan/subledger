"""Run one live agent that has only the Subledger MCP server (SPEC-015 section 1.11).

Usage, from the repository root:

    uv run python -m tools.agent_session.live --log PATH

It makes a scratch project with the `match-transfers` task and synthetic cases, starts
`claude -p` in an empty directory with no built-in tool, no other MCP server and no user or
project setting, sends one goal in plain words and writes the event stream to `PATH`. It stops
the session if the session's own list of tools holds anything else. Every run costs model
tokens. No test starts it. The scratch folder stays, so that you can read the run. Its path is
printed on standard error, and all of it is synthetic.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from collections.abc import Sequence
from pathlib import Path
from typing import IO, Any, Final

from subledger.testing.project import make_project
from tools.synth_match.generator import generate_records, render_csv

__all__ = ["command", "extras", "main"]

MODEL: Final = "claude-sonnet-5-6"
_SERVER: Final = "subledger"
_TASK: Final = "match-transfers"
_EXAMPLE: Final = Path(__file__).resolve().parents[2] / "tasks" / "examples" / _TASK / "task.yaml"
_SYSTEM: Final = (
    "You are an agent. Your only tools are those of one MCP server. Reach the goal of the user "
    "with them, then report in a few lines: what you did, the result and what got in your way."
)
_GOAL: Final = (
    "The Subledger project that your tools work on has a task named {task}: find the two sides of "
    "each transfer between a person's own accounts. A file of made-up (synthetic) cases for it is "
    "at {source}. Build a pipeline for this task, check it, run it and score it. Then tell me "
    "whether it passed the gate and what you would try next."
)
_LAUNCH: Final = "import sys\nfrom subledger.surfaces.launcher import main\nsys.exit(main())\n"


def command(claude: str, config: Path) -> list[str]:
    """The `claude -p` call that leaves the session nothing but the Subledger tools."""
    return [
        claude,
        "--print",
        "--model", MODEL,
        "--tools", "",  # no built-in tool: no shell, no file reader, no web
        "--mcp-config", str(config),
        "--strict-mcp-config",  # no other server, of the user or of the project
        "--setting-sources", "",  # no user, project or local setting, hook or memory file
        "--disable-slash-commands",
        "--no-session-persistence",
        "--allowedTools", f"mcp__{_SERVER}",
        "--system-prompt", _SYSTEM,
        "--output-format", "stream-json",
        "--verbose",
    ]  # fmt: skip


def extras(init: dict[str, Any]) -> list[str]:
    """What the session has beside the Subledger server, from its own first message."""
    prefix = f"mcp__{_SERVER}__"
    found = [f"tool {name}" for name in init["tools"] if not name.startswith(prefix)]
    found += [f"server {s['name']}" for s in init["mcp_servers"] if s["name"] != _SERVER]
    for key in ("slash_commands", "skills"):
        found += [f"{key} {item}" for item in init.get(key, [])]
    # Plugins built into the CLI cannot be turned off. They give no tool, command or skill, or
    # one of the lines above says so.
    plugins = init.get("plugins", [])
    found += [f"plugin {p['name']}" for p in plugins if not p["source"].endswith("@builtin")]
    if not any(name.startswith(prefix) for name in init["tools"]):
        found.append("no Subledger tool")
    return found


def _scratch() -> tuple[Path, Path, Path]:
    """A project with the task and its source file, an empty directory and the server config."""
    base = Path(tempfile.mkdtemp(prefix="agent-live-"))
    protected = base / "protected"
    os.environ["SUBLEDGER_PROTECTED_HOME"] = str(protected)  # not the user's store
    project = make_project(base, name="demo").root
    (project / "tasks" / _TASK).mkdir(parents=True)
    shutil.copy(_EXAMPLE, project / "tasks" / _TASK)
    source = project / f"{_TASK}.csv"
    source.write_bytes(render_csv(generate_records()))
    env = {
        "SUBLEDGER_PROJECT": str(project),
        "SUBLEDGER_PROTECTED_HOME": str(protected),
        "SUBLEDGER_AGENT": "1",
    }
    server = {
        "command": sys.executable,
        "args": ["-c", _LAUNCH, "mcp", "serve", "--profile", "research"],
        "env": env,
    }
    config = base / "mcp.json"
    config.write_text(json.dumps({"mcpServers": {_SERVER: server}}), "utf-8")
    work = base / "work"
    work.mkdir()
    return source, work, config


def _environment() -> dict[str, str]:
    """This environment without what a surrounding agent session put in it."""
    kept = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "SUBLEDGER"))}
    return {**kept, "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1", "CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1"}


def follow(argv: Sequence[str], goal: str, work: Path, out: IO[str], seconds: float = 900) -> int:
    """Send the goal, copy the events to `out` and return the exit code. It ends the session after
    `seconds`, on any fault, and when the session is not closed or never lists its tools (code 2).
    The MCP server ends when its session does."""
    with subprocess.Popen(  # noqa: S603 - a fixed command; the goal goes to stdin
        argv,
        cwd=work,
        env=_environment(),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        encoding="utf-8",
    ) as process:
        timer = threading.Timer(seconds, process.kill)  # it also ends the read of a silent session
        timer.start()
        try:
            assert process.stdin is not None  # noqa: S101 - both are pipes
            assert process.stdout is not None  # noqa: S101
            process.stdin.write(goal)
            process.stdin.close()
            listed = False
            for line in process.stdout:
                out.write(line)
                event: dict[str, Any] = json.loads(line)
                if (event.get("type"), event.get("subtype")) == ("system", "init"):
                    listed = True
                    found = extras(event)
                    if found:
                        sys.stderr.write(f"the session is not closed: {found}\n")
                        return 2
                    sys.stderr.write(f"tools: {len(event['tools'])}, all of {_SERVER}\n")
            code = process.wait()
            if not listed:
                sys.stderr.write("the session never listed its tools\n")
                return 2
            return code
        finally:
            timer.cancel()
            process.kill()  # nothing happens when it has ended


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.agent_session.live")
    parser.add_argument("--log", type=Path, required=True, help="where the event stream goes")
    log: Path = parser.parse_args(argv).log
    claude = shutil.which("claude")
    if claude is None:
        sys.stderr.write("`claude` is not on PATH.\n")
        return 2
    source, work, config = _scratch()
    goal = _GOAL.format(task=_TASK, source=source)
    sys.stderr.write(f"goal: {goal}\nscratch: {config.parent}\n")
    with log.open("w", encoding="utf-8", newline="\n") as out:
        return follow(command(claude, config), goal, work, out)


if __name__ == "__main__":
    sys.exit(main())
