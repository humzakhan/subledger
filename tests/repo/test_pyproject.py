"""REQ-001-03 and REQ-001-39: banned packages, and the `cuda` and `mlx` extras."""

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


# SPEC-001 section 1.2, the M1 extras: the packages and the platform marker of each.
_EXTRAS = {
    "cuda": (
        "sys_platform != 'darwin'",
        {"torch", "transformers", "peft", "accelerate", "bitsandbytes"},
    ),
    "mlx": (
        "sys_platform == 'darwin' and platform_machine == 'arm64'",
        {"mlx", "mlx-lm", "torch", "transformers"},
    ),
}


def _core_install(lock_text: str) -> set[str]:
    """Every package that `uv sync` without an extra can install, on any platform."""
    packages = tomllib.loads(lock_text)["package"]
    entries: dict[str, list[dict[str, object]]] = {}
    pending: list[dict[str, object]] = []
    for entry in packages:
        if "editable" in entry["source"]:
            pending = [*entry["dependencies"], *entry["dev-dependencies"]["dev"]]
        else:
            entries.setdefault(entry["name"], []).append(entry)
    found: set[str] = set()
    while pending:
        edge = pending.pop()
        name = str(edge["name"])
        extras = edge.get("extra", [])
        for entry in entries[name]:
            if name not in found:
                pending.extend(entry.get("dependencies", []))
            for extra in extras:
                pending.extend(entry.get("optional-dependencies", {}).get(extra, []))
        found.add(name)
    return found


def test_req_001_39_extras_markers_and_banned() -> None:
    """REQ-001-39: `pyproject.toml` MUST declare the extras `cuda` and `mlx` with the packages and
    platform markers of section 1.2, `uv.lock` MUST resolve for Linux, Windows and macOS arm64,
    `mlx-embeddings` MUST be in `tools/banned_deps.txt`, and no extra's package MUST be importable
    from a core-only install."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    for extra, (marker, names) in _EXTRAS.items():
        parts = [entry.split(";") for entry in project["optional-dependencies"][extra]]
        assert {entry[0].split(">=")[0] for entry in parts} == names
        assert [entry[1].strip() for entry in parts] == [marker] * len(names)

    lock_text = (ROOT / "uv.lock").read_text(encoding="utf-8")
    lock = tomllib.loads(lock_text)
    resolved = " ".join(lock["supported-markers"] + lock["required-markers"])
    for platform in ("linux", "win32", "darwin"):
        assert f"sys_platform == '{platform}'" in resolved

    banned = (ROOT / "tools" / "banned_deps.txt").read_text(encoding="utf-8").splitlines()
    assert "mlx-embeddings" in banned
    assert banned_in_lock(lock_text, set(banned)) == []

    installed = _core_install(lock_text)
    assert "pydantic" in installed
    assert not installed & (_EXTRAS["cuda"][1] | _EXTRAS["mlx"][1])


def test_req_010_01_build_backend_is_pinned_and_locked() -> None:
    """REQ-010-01 (build support), AGENTS section 6: the wheel test builds with
    `--no-build-isolation --offline`, so the build backend is a pinned dev dependency."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    pins = [e for e in project["dependency-groups"]["dev"] if e.startswith("hatchling")]
    assert len(pins) == 1
    name, _, version = pins[0].partition("==")
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    assert [p["version"] for p in lock["package"] if p["name"] == name] == [version]
