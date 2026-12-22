"""The synthetic data generator (SPEC-004 section 1.6)."""

import ast
import csv
import hashlib
import re
from collections.abc import Callable
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from pathlib import Path

    from tests.e2e.conftest import Workspace

pytestmark = pytest.mark.e2e

_LABELS = {
    "meals",
    "office_supplies",
    "software",
    "travel",
    "utilities",
    "rent",
    "payroll",
    "bank_fees",
}
# The default arguments on any platform give these bytes.
_DEFAULT_SHA256 = "e7f35a0ffb12d0ee1301beed9758b2616e6fa949817c72676216f5a3c0e5a891"


def test_req_004_12_generator_deterministic_and_floatless(
    make_workspace: "Callable[[str], Workspace]", repo_root: "Path"
) -> None:
    """REQ-004-12: The generator MUST be deterministic (same arguments, same bytes), MUST write the
    header and columns in section 1.6, MUST create no float, and MUST NOT repeat a
    `(date, description, amount)` triple.
    """
    workspace = make_workspace("generator")
    first = workspace.generate(out=workspace.root / "a.csv").read_bytes()
    second = workspace.generate(
        "--rows", "1000", "--seed", "20261221", "--ambiguous-pct", "3", out=workspace.root / "b.csv"
    ).read_bytes()
    assert first == second
    assert hashlib.sha256(first).hexdigest() == _DEFAULT_SHA256

    header, *rows = list(csv.reader(first.decode("ascii").splitlines()))
    assert header == ["date", "description", "amount", "currency", "category"]
    assert len(rows) == 1000
    for day, description, amount, currency, category in rows:
        assert re.fullmatch(r"2025-\d{2}-\d{2}", day)
        assert description
        assert re.fullmatch(r"\d+\.\d{2}", amount)
        assert currency == "USD"
        assert category in _LABELS
    assert len({(row[0], row[1], row[2]) for row in rows}) == len(rows)

    # No float: the source holds no float literal, no `float` name and no true division.
    for source in sorted((repo_root / "tools" / "synth_classify").glob("*.py")):
        for node in ast.walk(ast.parse(source.read_text(encoding="utf-8"))):
            assert not (isinstance(node, ast.Constant) and isinstance(node.value, float)), source
            assert not (isinstance(node, ast.Name) and node.id == "float"), source
            assert not isinstance(node, ast.Div), source
