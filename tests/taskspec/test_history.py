"""Saving a task spec with its history (SPEC-003 section 1.1)."""

from pathlib import Path

import pytest

from subledger.core.errors import ErrorCode, SubledgerError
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


def test_req_003_23_history_is_never_lost(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-003-23: a version in `task.yaml` that has no history file gets one before a new version
    is written, and a history file that exists is never replaced."""
    spec = load_task_file(EXAMPLE)
    first = save_task(tmp_path, spec)
    history = first.history_path.parent

    # Version 2 written by hand: it is the latest version, and it is kept before version 3.
    by_hand = first.path.read_bytes().replace(b"\nversion: 1\n", b"\nversion: 2\n")
    first.path.write_bytes(by_hand)
    with pytest.raises(TaskSpecError):  # other content needs a version above 2
        save_task(tmp_path, spec.model_copy(update={"version": 2, "description": "Other."}))
    save_task(tmp_path, spec.model_copy(update={"version": 3}))
    assert (history / "v2.yaml").read_bytes() == by_hand
    assert sorted(p.name for p in history.iterdir()) == ["v1.yaml", "v2.yaml", "v3.yaml"]

    # Another save creates the history file of this version first. The loser writes nothing.
    theirs = spec.model_copy(update={"version": 4, "description": "Of another save."})
    their_bytes = save_task(tmp_path / "scratch", theirs).path.read_bytes()
    make_directory = Path.mkdir

    def make_after_another_save(
        path: Path, mode: int = 0o777, parents: bool = False, exist_ok: bool = False
    ) -> None:
        make_directory(path, mode, parents, exist_ok)
        if path == history:
            (history / "v4.yaml").write_bytes(their_bytes)

    at_three = first.path.read_bytes()
    with monkeypatch.context() as during_the_save:
        during_the_save.setattr(Path, "mkdir", make_after_another_save)
        ours = spec.model_copy(update={"version": 4})
        with pytest.raises(SubledgerError) as refused:
            save_task(tmp_path, ours)
    assert refused.value.code is ErrorCode.E_VALIDATION
    assert "history/v4.yaml" in refused.value.message
    assert first.path.read_bytes() == at_three
    assert (history / "v4.yaml").read_bytes() == their_bytes

    # The retry sees a newer version, not a hand edit: task.yaml is only one version behind.
    with pytest.raises(TaskSpecError) as retried:
        save_task(tmp_path, ours)
    assert [i.code for i in retried.value.issues] == ["version_not_incremented"]
    # The other save stopped before it wrote task.yaml: saving its spec completes it.
    assert not save_task(tmp_path, theirs).created
    assert first.path.read_bytes() == their_bytes


def test_req_003_23_hand_edit_is_not_saved_over(tmp_path: Path) -> None:
    """REQ-003-23: saving an unchanged spec refuses when `task.yaml` was edited by hand without a
    new version, and leaves the edit in place."""
    spec = load_task_file(EXAMPLE)
    first = save_task(tmp_path, spec)
    # A comment is not an edit of the task.
    first.path.write_bytes(b"# a note\n" + first.path.read_bytes())
    assert not save_task(tmp_path, spec).created

    edited = load_task_file(first.path).model_copy(update={"description": "Edited by hand."})
    other = save_task(tmp_path / "scratch", edited).path.read_bytes()
    first.path.write_bytes(other)
    with pytest.raises(SubledgerError) as refused:
        save_task(tmp_path, spec)
    assert refused.value.code is ErrorCode.E_VALIDATION
    assert "history/v1.yaml" in refused.value.message
    assert first.path.read_bytes() == other


def test_req_003_23_hand_edit_blocks_a_new_version(tmp_path: Path) -> None:
    """REQ-003-23: saving a higher version refuses when `task.yaml` was edited by hand without a
    new version, leaves the edit in place and writes nothing."""
    spec = load_task_file(EXAMPLE)
    first = save_task(tmp_path, spec)
    changed = spec.model_copy(update={"description": "Edited by hand."})
    edit = save_task(tmp_path / "scratch", changed).path.read_bytes()
    first.path.write_bytes(edit)
    saved = first.history_path.read_bytes()

    with pytest.raises(SubledgerError) as refused:
        save_task(tmp_path, spec.model_copy(update={"version": 2}))
    assert refused.value.code is ErrorCode.E_VALIDATION
    assert "history/v1.yaml" in refused.value.message
    assert first.path.read_bytes() == edit
    assert [p.name for p in first.history_path.parent.iterdir()] == ["v1.yaml"]
    assert first.history_path.read_bytes() == saved


def test_req_003_23_unreadable_file_is_named(tmp_path: Path) -> None:
    """REQ-003-23: a `task.yaml` or history file that cannot be read as a task spec raises
    `E_TASK_SPEC_INVALID` that names the file, without its content, and nothing is written."""
    spec = load_task_file(EXAMPLE)
    first = save_task(tmp_path, spec)
    good = first.path.read_bytes()

    first.path.write_bytes(b"description: \xff secret-row\n")
    with pytest.raises(TaskSpecError) as refused:
        save_task(tmp_path, spec)
    assert refused.value.code is ErrorCode.E_TASK_SPEC_INVALID
    assert refused.value.message.startswith("task.yaml ")
    assert "secret-row" not in f"{refused.value.message} {refused.value.issues}"
    assert refused.value.__suppress_context__

    first.path.write_bytes(good)
    first.history_path.chmod(0o644)
    first.history_path.write_bytes(good[:40])  # cut short
    with pytest.raises(TaskSpecError) as damaged:
        save_task(tmp_path, spec.model_copy(update={"version": 2}))
    assert damaged.value.message.startswith("history/v1.yaml ")
    assert first.path.read_bytes() == good
    assert [p.name for p in first.history_path.parent.iterdir()] == ["v1.yaml"]
