"""Saving a task spec with its history (SPEC-003 section 1.1)."""

from pathlib import Path

import pytest

from subledger.core.errors import ErrorCode
from subledger.taskspec.history import save_task
from subledger.taskspec.loader import TaskSpecError, load_task_file, spec_hash
from tests.taskspec.conftest import EXAMPLE


def test_req_003_23_save_and_version_rule(tmp_path: Path) -> None:
    """REQ-003-23: `save_task` writes `task.yaml` and a read-only history file, does nothing for
    an unchanged spec and refuses a changed spec without a higher version."""
    spec = load_task_file(EXAMPLE)
    first = save_task(tmp_path, spec)
    folder = tmp_path / "tasks" / "classify-expense"
    assert (first.path, first.history_path) == (folder / "task.yaml", folder / "history/v1.yaml")
    assert first.created
    assert first.spec_hash == spec_hash(spec) == spec_hash(load_task_file(first.path))
    assert not first.history_path.stat().st_mode & 0o222  # read-only

    before = (first.path.read_bytes(), first.path.stat().st_mtime_ns)
    again = save_task(tmp_path, spec)
    assert not again.created
    assert (first.path.read_bytes(), first.path.stat().st_mtime_ns) == before

    changed = spec.model_copy(update={"description": "Another description."})
    with pytest.raises(TaskSpecError) as refused:
        save_task(tmp_path, changed)
    assert refused.value.code is ErrorCode.E_TASK_SPEC_INVALID
    assert [(i.path, i.code) for i in refused.value.issues] == [
        ("/version", "version_not_incremented")
    ]
    assert first.path.read_bytes() == before[0]

    second = save_task(tmp_path, changed.model_copy(update={"version": 2}))
    assert second.created
    assert load_task_file(second.path).version == 2
    assert first.history_path.read_bytes() == before[0]
    assert sorted(p.name for p in (folder / "history").iterdir()) == ["v1.yaml", "v2.yaml"]

    # A task file that was copied in has no history yet: its version is kept before the next one.
    other = tmp_path / "other"
    copied = other / "tasks" / "classify-expense" / "task.yaml"
    copied.parent.mkdir(parents=True)
    copied.write_bytes(EXAMPLE.read_bytes())
    with pytest.raises(TaskSpecError):
        save_task(other, changed)
    saved = save_task(other, changed.model_copy(update={"version": 2}))
    assert (saved.history_path.parent / "v1.yaml").read_bytes() == EXAMPLE.read_bytes()
