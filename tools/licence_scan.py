"""Licence scan for the locked dependencies (REQ-001-30, REQ-001-40, ADR-022).

Reads every package of `uv.lock`. A package that this platform can install needs the metadata of
the installed distribution of exactly that version: an uninstalled dependency is a failure, never a
skip (`licence_metadata_missing`). A package that only another platform can install needs a reviewed
`name==version` allowlist entry with its licence, read at the source: a licence expression the job
knows, or exactly `none declared` (`licence_unreviewed`).

AGPL, GPL (not LGPL) and a missing licence fail. A missing licence, a proprietary one and an
unknown `LicenseRef-` pass only with a reviewed `name==version` entry whose note cites an ADR
(ADR-025). The allowlist may exempt a GPL package by name. It never exempts an AGPL package.

An NVIDIA-licensed package (ADR-022) passes only with a `name==version` entry that cites ADR-022,
and only when it is reachable from the `cuda` extra and no other dependency group.
"""

import ast
import platform
import re
import sys
import tomllib
from argparse import ArgumentParser
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from importlib.metadata import Distribution
from pathlib import Path

__all__ = [
    "TARGET_ENVIRONMENTS",
    "Finding",
    "main",
    "marker_environment",
    "parse_allowlist",
    "scan",
]

_AGPL = re.compile(r"\bAGPL|GNU Affero", re.IGNORECASE)
_GPL = re.compile(r"\bGPL|GNU General Public", re.IGNORECASE)
_PROPRIETARY = re.compile(r"proprietary", re.IGNORECASE)
_LICENCE_REF = re.compile(r"LicenseRef-", re.IGNORECASE)
_NVIDIA = re.compile(r"NVIDIA", re.IGNORECASE)
_NVIDIA_EXTRA = "cuda"
_NVIDIA_ADR = "ADR-022"
_ADR_CITATION = re.compile(r"\bADR-\d{3}\b")
_EXPRESSION_JOIN = re.compile(r"\s+(?:AND|OR)\s+")
# A licence id that a pattern above judges. It must be the whole part of an expression, so that
# free text which only mentions one is not accepted (REQ-001-40).
_JUDGED_ID = re.compile(r"LicenseRef-[\w.-]+|A?GPL-[23]\.0(?:-only|-or-later|\+)?", re.IGNORECASE)
# The other licences that a reviewed line may record for a package this platform cannot install. A
# new one is added here after review.
_KNOWN_LICENCES = frozenset(
    {
        "apache software license",
        "apache-2.0",
        "bsd license",
        "bsd-2-clause",
        "bsd-3-clause",
        "bsl-1.0",
        "isc",
        "lgpl-2.1-only",
        "lgpl-2.1-or-later",
        "lgpl-3.0-only",
        "lgpl-3.0-or-later",
        "mit",
        "mpl-2.0",
        "nvidia proprietary software",
        "psf-2.0",
        "python software foundation license",
        "zlib",
    }
)
_LICENCE_FIELD_PREFIX_CHARS = 200  # a long `License` field is the licence text, not a name
_NO_LICENCE_VALUES = frozenset({"", "unknown", "none", "n/a"})
_VERSION_VARIABLES = frozenset({"python_version", "python_full_version"})
_REPO_ROOT = Path(__file__).resolve().parent.parent


def marker_environment(sys_platform: str, machine: str) -> dict[str, str]:
    """Return the PEP 508 marker values of one platform, for CPython 3.12."""
    system = {"linux": "Linux", "win32": "Windows", "darwin": "Darwin"}.get(sys_platform, "")
    return {
        "sys_platform": sys_platform,
        "platform_machine": machine,
        "platform_system": system,
        "os_name": "nt" if sys_platform == "win32" else "posix",
        "python_version": "3.12",
        "python_full_version": "3.12.0",
        "implementation_name": "cpython",
        "platform_python_implementation": "CPython",
    }


# The platforms that the lock covers (`tool.uv.environments` in pyproject.toml).
TARGET_ENVIRONMENTS: tuple[Mapping[str, str], ...] = (
    marker_environment("linux", "x86_64"),
    marker_environment("linux", "aarch64"),
    marker_environment("win32", "AMD64"),
    marker_environment("darwin", "arm64"),
)


@dataclass(frozen=True, slots=True)
class Finding:
    # licence_metadata_missing | licence_unreviewed | licence_nvidia | licence_agpl
    # | licence_gpl | licence_proprietary | licence_unknown
    code: str
    package: str
    version: str
    detail: str = ""


type _Node = tuple[str, str]  # (name, version)


def _normal(name: str) -> str:
    return name.strip().lower().replace("_", "-")


def parse_allowlist(text: str) -> dict[str, str]:
    """Parse the allowlist. Blank lines and `#` comments are ignored.

    `name: review note` exempts a GPL licence. `name==version: licence | review note` records a
    licence read at the source, and admits one that is missing. It admits one that is proprietary
    or a `LicenseRef-` only when the note cites an ADR.
    """
    allowed: dict[str, str] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, note = line.partition(":")
        licence, bar, review = note.partition("|")
        pinned = "==" in key
        complete = licence.strip() and (not pinned or (bar and review.strip()))
        if not separator or not key.strip() or not complete:
            form = "name==version: licence | review note" if pinned else "name: review note"
            msg = f"allowlist line {number} must read '{form}'"
            raise ValueError(msg)
        allowed[_normal(key)] = note.strip()
    return allowed


def _compare(left: str, op: ast.cmpop, right: str, *, as_version: bool) -> bool:
    if isinstance(op, ast.In):
        return left in right
    if isinstance(op, ast.NotIn):
        return left not in right
    a: tuple[int, ...] | str = left
    b: tuple[int, ...] | str = right
    if as_version:
        a, b = (tuple(int(part) for part in value.split(".")) for value in (left, right))
    results: dict[type[ast.cmpop], bool] = {
        ast.Eq: a == b,
        ast.NotEq: a != b,
        ast.Lt: a < b,  # pyright: ignore[reportOperatorIssue] - both sides have the same type
        ast.LtE: a <= b,  # pyright: ignore[reportOperatorIssue] - both sides have the same type
        ast.Gt: a > b,  # pyright: ignore[reportOperatorIssue] - both sides have the same type
        ast.GtE: a >= b,  # pyright: ignore[reportOperatorIssue] - both sides have the same type
    }
    if type(op) not in results:
        msg = "unsupported marker operator"
        raise ValueError(msg)
    return results[type(op)]


def _holds(node: ast.expr, environment: Mapping[str, str]) -> bool:
    """Evaluate a parsed marker. Anything this does not understand raises `ValueError`."""
    if isinstance(node, ast.BoolOp):
        results = [_holds(value, environment) for value in node.values]
        return all(results) if isinstance(node.op, ast.And) else any(results)
    if not isinstance(node, ast.Compare) or len(node.ops) != 1:
        msg = "unsupported marker expression"
        raise ValueError(msg)
    values: list[str] = []
    names: list[str] = []
    for side in (node.left, node.comparators[0]):
        if isinstance(side, ast.Name) and side.id in environment:
            names.append(side.id)
            values.append(environment[side.id])
        elif isinstance(side, ast.Constant) and isinstance(side.value, str):
            values.append(side.value)
        else:
            msg = "unsupported marker operand"
            raise ValueError(msg)
    as_version = any(name in _VERSION_VARIABLES for name in names)
    return _compare(values[0], node.ops[0], values[1], as_version=as_version)


@dataclass(frozen=True, slots=True)
class _Edge:
    name: str
    version: str | None
    extras: tuple[str, ...]
    marker: str | None


@dataclass(frozen=True, slots=True)
class _Package:
    node: _Node
    dependencies: tuple[_Edge, ...]
    extras: Mapping[str, tuple[_Edge, ...]]


@dataclass(frozen=True, slots=True)
class _Lock:
    packages: Mapping[_Node, _Package]  # without the project itself
    groups: Mapping[str, tuple[_Edge, ...]]  # "core", "extra:<name>" and "dev:<name>"


def _edges(entries: Iterable[Mapping[str, object]]) -> tuple[_Edge, ...]:
    edges: list[_Edge] = []
    for entry in entries:
        version, marker = entry.get("version"), entry.get("marker")
        extras = entry.get("extra")
        edges.append(
            _Edge(
                str(entry["name"]),
                None if version is None else str(version),
                tuple(str(extra) for extra in extras) if isinstance(extras, list) else (),  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType] - TOML array
                None if marker is None else str(marker),
            )
        )
    return tuple(edges)


def _read_lock(lock_text: str) -> _Lock:
    packages: dict[_Node, _Package] = {}
    groups: dict[str, tuple[_Edge, ...]] = {}
    for entry in tomllib.loads(lock_text).get("package", []):
        source = entry.get("source", {})
        extras = {
            name: _edges(items) for name, items in entry.get("optional-dependencies", {}).items()
        }
        if "editable" in source or "virtual" in source:  # the project itself
            groups["core"] = _edges(entry.get("dependencies", []))
            groups.update({f"extra:{name}": edges for name, edges in extras.items()})
            dev = entry.get("dev-dependencies", {})
            groups.update({f"dev:{name}": _edges(items) for name, items in dev.items()})
            continue
        node = (entry["name"], entry["version"])
        packages[node] = _Package(node, _edges(entry.get("dependencies", [])), extras)
    return _Lock(packages, groups)


def _reachable(lock: _Lock, roots: Iterable[_Edge], environment: Mapping[str, str]) -> set[_Node]:
    """Return the packages that `roots` install on this platform."""
    by_name: dict[str, list[_Node]] = {}
    for node in lock.packages:
        by_name.setdefault(node[0], []).append(node)
    pending = list(roots)
    seen: set[tuple[_Node, str | None]] = set()
    while pending:
        edge = pending.pop()
        if edge.marker and not _holds(ast.parse(edge.marker, mode="eval").body, environment):
            continue
        for node in by_name.get(edge.name, []):
            if edge.version is not None and node[1] != edge.version:
                continue
            package = lock.packages[node]
            for extra in (None, *edge.extras):
                if (node, extra) not in seen:
                    seen.add((node, extra))
                    pending.extend(
                        package.dependencies if extra is None else package.extras.get(extra, ())
                    )
    return {node for node, _extra in seen}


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


def _meaningful(licences: list[str]) -> list[str]:
    return [value for value in licences if value.strip().lower() not in _NO_LICENCE_VALUES]


def _cites_adr(note: str) -> bool:
    """Whether `note` names an ADR that `docs/adr/` holds."""
    records = _REPO_ROOT / "docs" / "adr"
    return any(any(records.glob(f"{adr}-*.md")) for adr in _ADR_CITATION.findall(note))


def _classifiable(text: str) -> bool:
    """Whether every part of the expression `text` is a licence that the job can judge."""
    parts = (
        part.strip("() ").removesuffix(" WITH LLVM-exception")
        for part in _EXPRESSION_JOIN.split(text)
    )
    return all(_JUDGED_ID.fullmatch(part) or part.lower() in _KNOWN_LICENCES for part in parts)


def _classify(licences: list[str], *, cited: bool, stands_in: bool) -> str | None:
    """Return the failure code for a licence list, or None when it is acceptable.

    `cited` says that a reviewed `name==version` line covers this package and that its note cites
    an ADR. `stands_in` says that no licence is declared, so `licences` holds what that line
    records.
    """
    meaningful = _meaningful(licences)
    if not meaningful or (stands_in and not cited):
        return "licence_unknown"
    if any(_AGPL.search(value) for value in meaningful):
        return "licence_agpl"
    if any(_GPL.search(value) for value in meaningful):
        return "licence_gpl"
    if not cited and any(_PROPRIETARY.search(value) for value in meaningful):
        return "licence_proprietary"
    if not cited and any(_LICENCE_REF.search(value) for value in meaningful):
        return "licence_unknown"
    return None


def _installed(node: _Node, search_path: list[str] | None) -> tuple[list[str] | None, str]:
    """Return the licences of the installed `node`, or None and why it is not there."""
    name, version = node
    found = (
        Distribution.discover(name=name)
        if search_path is None
        else Distribution.discover(name=name, path=search_path)
    )
    dist = next(iter(found), None)
    if dist is None:
        return None, "not installed"
    if dist.version != version:
        return None, f"installed {dist.version}"
    return _declared_licences(dist), ""


def _unreviewed(pinned: list[str]) -> str | None:
    """Why the reviewed line of a package that cannot be installed here does not do, or None."""
    if not pinned:
        return "add a name==version allowlist entry with its licence"
    if pinned[0].lower() == "none declared" or _classifiable(pinned[0]):
        return None
    return "the text before '|' must be a known licence expression or 'none declared'"


def _licence_finding(
    node: _Node,
    allowlist: Mapping[str, str],
    search_path: list[str] | None,
    *,
    elsewhere_only: bool,
    cuda_only: bool,
) -> Finding | None:
    """Return the finding of one locked package, or None when it passes."""
    name, version = node
    pin = allowlist.get(f"{_normal(name)}=={version}")
    pinned = [] if pin is None else [pin.partition("|")[0].strip()]
    stands_in = False
    if elsewhere_only:
        unreviewed = _unreviewed(pinned)
        if unreviewed is not None:
            return Finding("licence_unreviewed", name, version, unreviewed)
        licences = pinned
        stands_in = pinned[0].lower() == "none declared"
    else:
        installed, problem = _installed(node, search_path)
        if installed is None:
            return Finding("licence_metadata_missing", name, version, problem)
        stands_in = not _meaningful(installed)
        licences = pinned if stands_in else installed

    nvidia = (
        _normal(name).startswith("nvidia-")
        or "+cu" in version  # a CUDA wheel holds NVIDIA libraries
        or any(_NVIDIA.search(value) for value in (*licences, pin or ""))
    )
    if nvidia:
        note = "" if pin is None else pin.partition("|")[2]
        if _NVIDIA_ADR not in _ADR_CITATION.findall(note):
            detail = f"needs a name==version allowlist entry that cites {_NVIDIA_ADR}"
            return Finding("licence_nvidia", name, version, detail)
        if not cuda_only:
            detail = f"reachable without the {_NVIDIA_EXTRA} extra"
            return Finding("licence_nvidia", name, version, detail)

    cited = pin is not None and _cites_adr(pin.partition("|")[2])
    code = _classify(licences, cited=cited, stands_in=stands_in)
    if code is None or (code == "licence_gpl" and _normal(name) in allowlist):
        return None
    return Finding(code, name, version)


def scan(
    lock_text: str,
    allowlist: dict[str, str],
    search_path: list[str] | None = None,
    *,
    environment: Mapping[str, str] | None = None,
) -> list[Finding]:
    """Return the findings of the failing locked packages, for this platform by default."""
    if environment is None:
        environment = marker_environment(sys.platform, platform.machine())
    lock = _read_lock(lock_text)
    every_group = [edge for edges in lock.groups.values() for edge in edges]
    here = _reachable(lock, every_group, environment)
    from_cuda: set[_Node] = set()
    without_cuda: set[_Node] = set()
    for target in TARGET_ENVIRONMENTS:
        for group, edges in lock.groups.items():
            found = _reachable(lock, edges, target)
            (from_cuda if group == f"extra:{_NVIDIA_EXTRA}" else without_cuda).update(found)

    findings = (
        _licence_finding(
            node,
            allowlist,
            search_path,
            elsewhere_only=node not in here and node in from_cuda | without_cuda,
            cuda_only=node in from_cuda - without_cuda,
        )
        for node in lock.packages
    )
    return [finding for finding in findings if finding is not None]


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
