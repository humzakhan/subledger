"""Installing a preset into a project."""

import shutil
from pathlib import Path

import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.presets.install import install_preset
from subledger.presets.loader import PRESETS_ROOT, load_presets
from subledger.taskspec.loader import load_task_file


def _files(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file()
    }


def test_req_014_04_install_copies_and_never_mutates(tmp_path: Path) -> None:
    """REQ-014-04: installing copies the task spec and context into the project and modifies no
    file inside the preset."""
    presets = tmp_path / "presets"
    shutil.copytree(PRESETS_ROOT / "sales-tax-code", presets / "sales-tax-code")
    context = presets / "sales-tax-code" / "context" / "codes.csv"
    context.parent.mkdir()
    context.write_bytes(b"code,meaning\nexempt,synthetic\n")
    before = _files(presets)
    project = tmp_path / "project"
    project.mkdir()
    (preset,) = load_presets(presets)

    installed = install_preset(preset, project)

    folder = project / "tasks" / "sales-tax-code"
    assert installed == folder / "task.yaml"
    assert load_task_file(installed) == preset.task
    assert _files(folder) == {
        "task.yaml": before["sales-tax-code/task.yaml"],
        "context/codes.csv": before["sales-tax-code/context/codes.csv"],
    }
    assert _files(presets) == before
    install_preset(preset, project)  # the same files again are not an error

    edited = installed.read_bytes() + b"# edited by the owner\n"
    installed.write_bytes(edited)
    with pytest.raises(SubledgerError) as refused:
        install_preset(preset, project)
    assert refused.value.code is ErrorCode.E_VALIDATION
    assert installed.read_bytes() == edited
    assert _files(presets) == before
