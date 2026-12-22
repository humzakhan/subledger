"""The `subledger` script without the `mcp` extra."""

import subprocess
import sys

_BLOCKED = """
import sys


class Blocker:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in ("mcp", "mcp_types"):
            raise ImportError("blocked: " + name)
        return None


sys.meta_path.insert(0, Blocker())

import subledger.cli.main

calls = []
real = subledger.cli.main.main
subledger.cli.main.main = lambda argv=None: calls.append(argv) or 7

from subledger.surfaces.launcher import main

passed = [[], ["mcp"], ["mcp", "list"], ["serve", "mcp"], ["--json", "mcp", "serve"], None]
assert [main(argv) for argv in passed] == [7] * len(passed)
assert calls == passed
assert main(["mcp", "serve"]) == 2
assert main(["mcp", "serve", "--profile", "research"]) == 2
assert calls == passed
assert "subledger.surfaces.mcp_server" not in sys.modules
assert real(["commands", "--json"]) == 0
"""


def test_req_013_38_cli_runs_without_mcp_extra() -> None:
    """REQ-013-38: With the `mcp` package unimportable, `subledger.surfaces.launcher.main` MUST
    pass every argument list that does not start with `mcp serve` to `subledger.cli.main.main`
    unchanged, and `mcp serve` MUST exit 2 with a stderr line that names the `mcp` extra."""
    done = subprocess.run(
        [sys.executable, "-c", _BLOCKED], capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stderr
    assert '"ok":true' in done.stdout
    lines = done.stderr.splitlines()
    assert len(lines) == 2
    assert all("subledger[mcp]" in line for line in lines)
