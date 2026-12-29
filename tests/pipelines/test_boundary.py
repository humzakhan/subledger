"""`subledger.pipelines` reaches no holdout data (REQ-015-07)."""

import ast
from pathlib import Path

import subledger.pipelines

_FORBIDDEN = ("subledger.scoring", "subledger.data.holdout", "subledger.storage.protected")


def test_req_015_07_no_protected_access() -> None:
    """REQ-015-07: no import of the scorer, the holdout routine or the protected store."""
    files = sorted(Path(subledger.pipelines.__file__).parent.rglob("*.py"))
    assert len(files) > 5
    for path in files:
        for node in ast.walk(ast.parse(path.read_text("utf-8"))):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [f"{node.module}.{alias.name}" for alias in node.names]
            assert not [n for n in names if n.startswith(_FORBIDDEN)], path.name
            if isinstance(node, ast.Attribute):
                assert node.attr != "protected", path.name
