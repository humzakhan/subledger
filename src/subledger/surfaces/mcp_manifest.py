"""The MCP tools (SPEC-013 section 1.9). This is data: it does not import the MCP SDK.

`TOOLS` is built from the feature modules (REQ-001-44).
"""

from typing import Final

from subledger.api.catalog import FEATURES
from subledger.api.features.common import McpTool, compose_tools

__all__ = [
    "EXCLUDED_OPERATIONS",
    "FORBIDDEN_WORDS",
    "REFUSED_UNDER_GUARD",
    "TOOLS",
    "McpTool",
    "input_fields",
]

EXCLUDED_OPERATIONS: Final = frozenset(
    {
        "model.promote",
        "approval.issue",
        "ledger.show",
        "data.import",
        "data.readiness",
        "eval.compare",
    }
)
# Not listed and not run when `mcp serve` starts in an agent session (REQ-013-45).
REFUSED_UNDER_GUARD: Final = frozenset({"project_init"})
FORBIDDEN_WORDS: Final = (
    "holdout",
    "promote",
    "promotion",
    "approval",
    "approve",
    "token",
    "budget",
    "ledger",
    "secret",
)


def input_fields(tool: McpTool) -> dict[str, bool]:
    """Return each input field of a tool and whether it is required."""
    entries = [entry.strip() for entry in tool.input_type.strip("{}").split(",")]
    return {entry.removesuffix("?"): not entry.endswith("?") for entry in entries if entry}


TOOLS: Final = compose_tools(FEATURES)
