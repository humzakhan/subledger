"""Licence scan for the locked dependencies (REQ-001-30).

Reads every `name==version` in `uv.lock` and the metadata of the installed distribution of exactly
that version. A locked package that is not installed, or installed at another version, fails with
`licence_metadata_missing`: an uninstalled dependency is a failure, never a skip. AGPL and GPL (not
LGPL) and a missing licence fail. The allowlist may exempt a GPL or unknown-licence package with a
review note. It never exempts an AGPL package.
"""

import re
import sys
import tomllib
from argparse import ArgumentParser
from collections.abc import Sequence
from dataclasses import dataclass
from importlib.metadata import Distribution
from pathlib import Path

__all__ = ["Finding", "main", "parse_allowlist", "scan"]

_AGPL = re.compile(r"\bAGPL|GNU Affero", re.IGNORECASE)
_GPL = re.compile(r"\bGPL|GNU General Public", re.IGNORECASE)
_LICENCE_FIELD_PREFIX_CHARS = 200  # a long `License` field is the licence text, not a name
_NO_LICENCE_VALUES = frozenset({"", "unknown", "none", "n/a"})
_REPO_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True, slots=True)
class Finding:
    code: str  # licence_metadata_missing | licence_agpl | licence_gpl | licence_unknown
    package: str
    version: str
    detail: str = ""


def parse_allowlist(text: str) -> dict[str, str]:
    """Parse `name: review note` lines. Blank lines and `#` comments are ignored."""
    allowed: dict[str, str] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        name, separator, note = line.partition(":")
        if not separator or not name.strip() or not note.strip():
            msg = f"allowlist line {number} must read 'name: review note'"
            raise ValueError(msg)
        allowed[name.strip().lower().replace("_", "-")] = note.strip()
    return allowed


def _locked_packages(lock_text: str) -> list[tuple[str, str]]:
    packages: list[tuple[str, str]] = []
    for entry in tomllib.loads(lock_text).get("package", []):
        source = entry.get("source", {})
        if "editable" in source or "virtual" in source:
            continue  # the project itself
        packages.append((entry["name"], entry["version"]))
    return packages


def _declared_licences(dist: Distribution) -> list[str]:
    """Return the licence strings of a distribution, most precise source first."""
    meta = dist.metadata
    expression = (meta.get("License-Expression") or "").strip()
    if expression:
        return [expression]
    classifiers = [
        value for value in meta.get_all("Classifier") or [] if value.startswith("License ::")
    ]
    if classifiers:
        return classifiers
    field = (meta.get("License") or "").strip()
    return [field[:_LICENCE_FIELD_PREFIX_CHARS]] if field else []


def _classify(licences: list[str]) -> str | None:
    """Return the failure code for a licence list, or None when it is acceptable."""
    meaningful = [value for value in licences if value.strip().lower() not in _NO_LICENCE_VALUES]
    if not meaningful:
        return "licence_unknown"
    if any(_AGPL.search(value) for value in meaningful):
        return "licence_agpl"
    if any(_GPL.search(value) for value in meaningful):
        return "licence_gpl"
    return None


def scan(
    lock_text: str, allowlist: dict[str, str], search_path: list[str] | None = None
) -> list[Finding]:
    """Return one finding per failing locked package."""
    findings: list[Finding] = []
    for name, version in _locked_packages(lock_text):
        found = (
            Distribution.discover(name=name)
            if search_path is None
            else Distribution.discover(name=name, path=search_path)
        )
        dist = next(iter(found), None)
        if dist is None or dist.version != version:
            installed = "not installed" if dist is None else f"installed {dist.version}"
            findings.append(Finding("licence_metadata_missing", name, version, installed))
            continue
        code = _classify(_declared_licences(dist))
        if code is None:
            continue
        if code != "licence_agpl" and name.lower().replace("_", "-") in allowlist:
            continue
        findings.append(Finding(code, name, version))
    return findings


def main(argv: Sequence[str] | None = None) -> int:
    """Scan the repository lock. Exit 0 when every locked package passes."""
    parser = ArgumentParser(prog="python -m tools.licence_scan")
    parser.add_argument("--root", type=Path, default=_REPO_ROOT)
    args = parser.parse_args(argv)
    lock_text = (args.root / "uv.lock").read_text(encoding="utf-8")
    allowlist_path = args.root / "tools" / "licence_allowlist.txt"
    allowlist = parse_allowlist(allowlist_path.read_text(encoding="utf-8"))
    findings = scan(lock_text, allowlist)
    for finding in findings:
        sys.stdout.write(
            f"{finding.code}: {finding.package}=={finding.version} {finding.detail}".rstrip() + "\n"
        )
    sys.stdout.write(f"licence_scan: {len(findings)} failure(s)\n")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
