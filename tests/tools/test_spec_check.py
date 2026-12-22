"""REQ-001-06: spec_check reports SC-01 for a REQ that no AC names, and passes on this repository."""

import json
import subprocess
import sys
from pathlib import Path

from tools import spec_check

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _run(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "tools.spec_check", "--root", str(root), "--json"],
        capture_output=True,
        text=True,
        check=False,
        cwd=ROOT,
    )


def test_req_001_06_req_without_ac() -> None:
    """REQ-001-06: SC-01 for a REQ no AC names, withdrawn exempt; ok on this repository."""
    violations = spec_check.check_root(FIXTURES / "bad")
    assert [(v.rule, v.id, v.message) for v in violations] == [
        ("SC-01", "REQ-900-02", "REQ has no AC")
    ]
    assert violations[0].file == "docs/spec/SPEC-900-fixture.md"
    assert violations[0].line == 5

    bad = _run(FIXTURES / "bad")
    assert bad.returncode == 1
    assert json.loads(bad.stdout)["ok"] is False

    good = _run(FIXTURES / "good")
    assert good.returncode == 0
    assert json.loads(good.stdout) == {"ok": True, "violations": []}

    repo = _run(ROOT)
    assert repo.returncode == 0, repo.stdout
    assert json.loads(repo.stdout)["ok"] is True
