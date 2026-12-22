"""REQ-001-03: no banned package is in uv.lock, and the test fails if one is added."""

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def banned_in_lock(lock_text: str, banned: set[str]) -> list[str]:
    names = {
        entry["name"].lower().replace("_", "-") for entry in tomllib.loads(lock_text)["package"]
    }
    return sorted(names & banned)


def test_req_001_03_lock_has_no_banned_packages() -> None:
    """REQ-001-03: no package named in tools/banned_deps.txt may appear in uv.lock."""
    lines = (ROOT / "tools" / "banned_deps.txt").read_text(encoding="utf-8").splitlines()
    banned = {line.strip().lower() for line in lines if line.strip() and not line.startswith("#")}
    assert {"pymupdf", "fitz", "mupdf"} <= banned

    assert banned_in_lock((ROOT / "uv.lock").read_text(encoding="utf-8"), banned) == []

    # The check must fail when a banned package is added to a lock.
    poisoned = '[[package]]\nname = "PyMuPDF"\nversion = "1.0"\n'
    assert banned_in_lock(poisoned, banned) == ["pymupdf"]
