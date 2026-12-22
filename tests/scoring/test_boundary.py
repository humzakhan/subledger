"""Only the scorer's evaluator may read the holdout."""

import ast
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "src" / "subledger"
READER = SOURCE / "scoring" / "evaluator.py"


def _mentions(path: Path) -> bool:
    """True when the module refers to `holdout_read`, directly or by name in a string."""
    for node in ast.walk(ast.parse(path.read_text("utf-8"))):
        if (
            (isinstance(node, ast.Attribute) and node.attr == "holdout_read")
            or (isinstance(node, ast.Name) and node.id == "holdout_read")
            or (isinstance(node, ast.alias) and node.name == "holdout_read")
            or (isinstance(node, ast.Constant) and node.value == "holdout_read")
        ):
            return True
    return False


def test_req_007_01_only_evaluator_reads_holdout() -> None:
    """REQ-007-01: no module but `scoring/evaluator.py` calls `holdout_read`."""
    readers = [path for path in sorted(SOURCE.rglob("*.py")) if _mentions(path)]
    assert readers == [READER]
