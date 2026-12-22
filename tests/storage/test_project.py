"""REQ-001-15, 001-16, 001-17. All data is synthetic."""

import sys
import tomllib
from pathlib import Path

import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.storage import Project
from subledger.testing.project import make_project


def _snapshot(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes() if path.is_file() else b""
        for path in sorted(root.rglob("*"))
    }


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no POSIX mode bits")
def test_req_001_15_init_creates_layout(tmp_path: Path) -> None:
    """REQ-001-15: init MUST create exactly the layout and a 0700 protected store, and open
    MUST reject any other key in project.toml."""
    project = make_project(tmp_path)

    assert sorted(path.name for path in project.root.iterdir()) == [
        ".subledger",
        "data",
        "project.toml",
        "runs",
        "tasks",
    ]
    assert project.protected().root == (tmp_path / "protected" / project.config.project_id)
    assert project.protected().root.stat().st_mode & 0o777 == 0o700
    toml_path = project.root / "project.toml"
    text = toml_path.read_text(encoding="utf-8")
    parsed = tomllib.loads(text)
    assert set(parsed) == {"project", "privacy"}
    assert set(parsed["project"]) == {"schema_version", "project_id", "name", "created_at"}
    assert set(parsed["privacy"]) == {"default_class"}

    for extra in ("[budget]\ntotal = 1\n", "[scoring]\nx = 1\n", 'max_usd = "5"\n'):
        toml_path.write_text(text + extra, encoding="utf-8")
        with pytest.raises(SubledgerError) as caught:
            Project.open(project.root)
        assert caught.value.code is ErrorCode.E_VALIDATION


def test_req_001_16_init_twice_errors_without_change(tmp_path: Path) -> None:
    """REQ-001-16: a second init MUST raise E_PROJECT_EXISTS and change no file."""
    project = make_project(tmp_path)
    before = _snapshot(tmp_path)

    with pytest.raises(SubledgerError) as caught:
        make_project(tmp_path)

    assert caught.value.code is ErrorCode.E_PROJECT_EXISTS
    assert _snapshot(tmp_path) == before
    assert project.root.exists()

    # A deleted project.toml does not free the binding of a store that still exists.
    (project.root / "project.toml").unlink()
    before = _snapshot(tmp_path)
    with pytest.raises(SubledgerError) as bound:
        make_project(tmp_path)
    assert bound.value.code is ErrorCode.E_PROJECT_EXISTS
    assert _snapshot(tmp_path) == before


def test_req_001_17_open_walks_up(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-001-17: open MUST resolve flag, then SUBLEDGER_PROJECT, then an upward search."""
    first = make_project(tmp_path, name="first")
    second = make_project(tmp_path, name="second")
    deep = second.root / "data" / "a" / "b"
    deep.mkdir(parents=True)
    outside = tmp_path / "outside"
    outside.mkdir()

    monkeypatch.chdir(deep)
    assert Project.open().root == second.root
    monkeypatch.setenv("SUBLEDGER_PROJECT", str(first.root))
    assert Project.open().root == first.root
    assert Project.open(deep).root == second.root
    monkeypatch.delenv("SUBLEDGER_PROJECT")
    monkeypatch.chdir(outside)
    with pytest.raises(SubledgerError) as caught:
        Project.open()
    assert caught.value.code is ErrorCode.E_PROJECT_NOT_FOUND
