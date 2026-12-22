"""REQ-001-30: the licence scan denies AGPL, GPL, unknown and uninstalled packages."""

import tomllib
from pathlib import Path

import pytest

from tools import licence_scan

ROOT = Path(__file__).resolve().parents[2]


def _install_fake(site: Path, name: str, version: str, headers: list[str]) -> None:
    dist_info = site / f"{name}-{version}.dist-info"
    dist_info.mkdir(parents=True)
    lines = ["Metadata-Version: 2.1", f"Name: {name}", f"Version: {version}", *headers]
    (dist_info / "METADATA").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _lock(*packages: tuple[str, str]) -> str:
    return "\n".join(f'[[package]]\nname = "{n}"\nversion = "{v}"\n' for n, v in packages)


def test_req_001_30_scan_denies_agpl_gpl_unknown_and_uninstalled(tmp_path: Path) -> None:
    """REQ-001-30: AGPL, GPL, no licence and a missing install fail; LGPL and allowlist behave."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["license"] == "Apache-2.0"
    assert "Apache License" in (ROOT / "LICENSE").read_text(encoding="utf-8")

    site = tmp_path / "site"
    _install_fake(site, "fakeagpl", "1.0", ["License-Expression: AGPL-3.0-or-later"])
    _install_fake(site, "fakegpl", "1.0", ["License-Expression: GPL-3.0-only"])
    _install_fake(site, "fakenone", "1.0", [])
    _install_fake(site, "fakelgpl", "1.0", ["License-Expression: LGPL-3.0-or-later"])
    _install_fake(site, "fakemit", "1.0", ["License-Expression: MIT"])
    _install_fake(site, "fakeold", "1.0", [])
    lock = _lock(
        ("fakeagpl", "1.0"),
        ("fakegpl", "1.0"),
        ("fakenone", "1.0"),
        ("fakelgpl", "1.0"),
        ("fakemit", "1.0"),
        ("fakegone", "1.0"),  # locked but not installed
        ("fakeold", "2.0"),  # installed at another version
    )
    path = [str(site)]

    codes = {f.package: f.code for f in licence_scan.scan(lock, {}, path)}
    assert codes == {
        "fakeagpl": "licence_agpl",
        "fakegpl": "licence_gpl",
        "fakenone": "licence_unknown",
        "fakegone": "licence_metadata_missing",
        "fakeold": "licence_metadata_missing",
    }  # LGPL and MIT pass

    # The allowlist may exempt GPL and unknown packages, never AGPL, and never a missing install.
    allow = licence_scan.parse_allowlist(
        "# review notes\nfakeagpl: reviewed\nfakegpl: reviewed, tool only\nfakenone: reviewed\n"
        "fakegone: reviewed\n"
    )
    codes = {f.package: f.code for f in licence_scan.scan(lock, allow, path)}
    assert codes == {
        "fakeagpl": "licence_agpl",
        "fakegone": "licence_metadata_missing",
        "fakeold": "licence_metadata_missing",
    }

    with pytest.raises(ValueError, match="review note"):
        licence_scan.parse_allowlist("fakegpl\n")
