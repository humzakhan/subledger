"""Docs-as-spec consistency checker. M0 builds rule SC-01 only (ADR-016).

SC-01: a `REQ-nnn-nn` that no `AC-nnn-nn` names is a violation. A `[withdrawn]` REQ is exempt.
Rules SC-02 to SC-09 are M1 (REQ-001-07 to REQ-001-12).
"""

import json
import re
import sys
from argparse import ArgumentParser
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

__all__ = ["Violation", "check_root", "main"]

# `- **REQ-001-01** `[M0 · S-M0-01]` text`; a withdrawn REQ carries `[withdrawn]` after the ID.
_REQ_LINE = re.compile(r"^- \*\*(REQ-\d{3}-\d{2})\*\*\s*(.*)$")
# `- **AC-001-01** `[REQ-001-01]` `tests/path.py::test_name``
_AC_LINE = re.compile(r"^- \*\*AC-\d{3}-\d{2}\*\*\s*`\[([^\]]*)\]`")
_REQ_ID = re.compile(r"REQ-\d{3}-\d{2}")
_WITHDRAWN = re.compile(r"^`\[withdrawn\]`")
_SCAN_DIRS = ("docs", "plans")


@dataclass(frozen=True, slots=True)
class Violation:
    rule: str
    file: str
    line: int
    id: str
    message: str


def _markdown_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for name in _SCAN_DIRS:
        base = root / name
        if base.is_dir():
            files.extend(sorted(base.rglob("*.md")))
    return files


def _lines_outside_fences(text: str) -> list[tuple[int, str]]:
    lines: list[tuple[int, str]] = []
    in_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        elif not in_fence:
            lines.append((number, line))
    return lines


def check_root(root: Path) -> list[Violation]:
    """Return the SC-01 violations under `root/docs` and `root/plans`, in file and line order."""
    requirements: list[tuple[str, int, str]] = []  # (file, line, id), withdrawn left out
    named: set[str] = set()
    for path in _markdown_files(root):
        relative = path.relative_to(root).as_posix()
        for number, line in _lines_outside_fences(path.read_text(encoding="utf-8")):
            if (ac := _AC_LINE.match(line)) is not None:
                named.update(_REQ_ID.findall(ac.group(1)))
            elif (req := _REQ_LINE.match(line)) is not None and not _WITHDRAWN.match(req.group(2)):
                requirements.append((relative, number, req.group(1)))
    return [
        Violation("SC-01", file, number, req_id, "REQ has no AC")
        for file, number, req_id in requirements
        if req_id not in named
    ]


def main(argv: Sequence[str] | None = None) -> int:
    """Run the checks. Exit 0 when there is no violation, 1 when there is any."""
    parser = ArgumentParser(prog="python -m tools.spec_check")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    violations = check_root(args.root)
    if args.as_json:
        payload = {"ok": not violations, "violations": [asdict(item) for item in violations]}
        sys.stdout.write(json.dumps(payload) + "\n")
    else:
        for item in violations:
            sys.stdout.write(f"{item.file}:{item.line}: {item.rule} {item.id} {item.message}\n")
        sys.stdout.write(f"spec_check: {len(violations)} violation(s)\n")
    return 1 if violations else 0
