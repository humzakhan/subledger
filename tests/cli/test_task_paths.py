"""REQ-001-37: task files are confined in an agent session. All data is synthetic."""

import shutil
import sys
from pathlib import Path

import pytest

from subledger.storage.project import Project
from subledger.testing.project import make_project

if sys.platform == "win32":
    import _winapi

_TASK = "expense-kind"
_RECIPE = "business-or-personal"


def _link_dir(link: Path, target: Path) -> None:
    """A directory link that needs no privilege: a junction on Windows, a symlink elsewhere."""
    if sys.platform == "win32":
        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


def _unlink_dir(link: Path) -> None:
    if sys.platform == "win32":
        link.rmdir()
    else:
        link.unlink()


def _remove_tree(directory: Path) -> None:
    for path in directory.rglob("*"):
        if path.is_file():
            path.chmod(0o644)  # a history file is read-only, which stops Windows
    shutil.rmtree(directory)


def _snapshot(directory: Path) -> dict[str, bytes | None]:
    """Every file and directory below `directory`, with the bytes of the files."""
    return {
        path.relative_to(directory).as_posix(): path.read_bytes() if path.is_file() else None
        for path in directory.rglob("*")
    }


def _refuses_linked_folders(  # noqa: PLR0913 - one per part under test
    cli, *, tmp_path: Path, root: Path, store: Path, saved: Path, commands: list[list[str]]
) -> None:
    """A task folder that leads out of the project, or into the protected store: whether it is
    empty or holds a valid task, nothing is read from it and nothing is written to it."""
    custom, recipe, plan = commands
    for place in (tmp_path / "outside", store / "planted"):
        for target, args, name in (
            (place / "empty", [custom], _TASK),
            (place / "recipe", [recipe], _RECIPE),
            (place / "full", [custom, plan], _TASK),
        ):
            if target.name == "full":
                shutil.copytree(saved, target)
            else:
                target.mkdir(parents=True)
            before = _snapshot(target)
            _link_dir(root / "tasks" / name, target)
            for command in args:
                assert cli(*command).error_code == "E_VALIDATION", (target, command)
            assert _snapshot(target) == before, target
            _unlink_dir(root / "tasks" / name)


def test_req_001_37_task_files_confined(
    cli, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-001-37: with `SUBLEDGER_AGENT=1` a path that, after links, is not inside the project
    directory and outside the protected home MUST be refused, and nothing is written. The paths
    here are `tasks/<name>/task.yaml` and its history files, read and written."""
    root = make_project(tmp_path, name="books").root
    store = Project.open(root).protected().root
    tail = ["--project", str(root), "--json"]
    custom = [
        *("task", "new", "--name", _TASK, "--description", "Tag a synthetic expense."),
        *("--label", "meals", "--label", "travel", *tail),
    ]
    recipe = ["task", "new", "--recipe", _RECIPE, *tail]
    plan = ["task", "plan", "--task", _TASK, *tail]
    monkeypatch.setenv("SUBLEDGER_AGENT", "1")

    # Plain files inside the project are written and read.
    assert cli(*custom).code == 0
    assert cli(*custom).code == 0
    assert cli(*recipe).code == 0
    assert cli(*plan).error_code == "E_HOLDOUT_NOT_LOCKED"
    folder = root / "tasks" / _TASK
    _remove_tree(root / "tasks" / _RECIPE)
    saved = tmp_path / "saved"
    shutil.copytree(folder, saved)
    _remove_tree(folder)

    _refuses_linked_folders(
        cli, tmp_path=tmp_path, root=root, store=store, saved=saved, commands=[custom, recipe, plan]
    )

    # A history folder that leads out.
    shutil.copytree(saved, folder)
    _remove_tree(folder / "history")
    elsewhere = tmp_path / "outside" / "history"
    elsewhere.mkdir()
    _link_dir(folder / "history", elsewhere)
    assert cli(*custom).error_code == "E_VALIDATION"
    assert _snapshot(elsewhere) == {}
    _unlink_dir(folder / "history")
    shutil.copytree(saved / "history", folder / "history")

    # A file link that leads out: `task.yaml`, then a history file. Both are valid copies.
    kept = tmp_path / "outside" / "kept.yaml"
    for name in ("task.yaml", "history/v1.yaml"):
        link = folder / name
        shutil.copyfile(link, kept)
        link.chmod(0o644)  # a history file is read-only
        link.unlink()
        try:
            link.symlink_to(kept)
        except OSError:
            pytest.skip("This system cannot create symlinks; the directory links passed.")
        before = kept.read_bytes()
        assert cli(*custom).error_code == "E_VALIDATION", name
        if name == "task.yaml":
            assert cli(*plan).error_code == "E_VALIDATION"
        assert kept.read_bytes() == before
        assert link.is_symlink()
        link.unlink()
        shutil.copyfile(kept, link)
