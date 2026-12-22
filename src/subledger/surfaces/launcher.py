"""The `subledger` script: `mcp serve`, or the command line unchanged (REQ-013-38).

The MCP server and the `mcp` package are imported only for `mcp serve`.
"""

import sys
from importlib import import_module
from typing import Literal

from subledger.cli.main import main as cli_main

__all__ = ["main"]

_USAGE = "usage: subledger mcp serve [--profile use|research]"
_NO_EXTRA = 'subledger mcp serve needs the mcp extra: pip install "subledger[mcp]"'


def _profile(options: list[str]) -> Literal["use", "research"] | None:
    match options:
        case [] | ["--profile", "use"] | ["--profile=use"]:
            return "use"
        case ["--profile", "research"] | ["--profile=research"]:
            return "research"
        case _:
            return None


def main(argv: list[str] | None = None) -> int:
    """Run the `subledger` script and return its exit code."""
    arguments = sys.argv[1:] if argv is None else argv
    if arguments[:2] != ["mcp", "serve"]:
        return cli_main(argv)
    profile = _profile(arguments[2:])
    if profile is None:
        sys.stderr.write(f"{_USAGE}\n")
        return 2
    try:
        import_module("mcp")
    except ImportError:
        sys.stderr.write(f"{_NO_EXTRA}\n")
        return 2
    from subledger.surfaces.mcp_server import serve  # noqa: PLC0415 - needs the mcp extra

    return serve(profile)


if __name__ == "__main__":
    sys.exit(main())
