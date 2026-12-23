"""Save a task spec with an immutable copy of every version (SPEC-003 section 1.1)."""

import os
import re
from pathlib import Path
from typing import Final, override

import yaml
from pydantic import BaseModel, ConfigDict

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.fsio import atomic_write_bytes
from subledger.taskspec.loader import TaskSpecError, TaskSpecIssue, load_task_text, spec_hash
from subledger.taskspec.models import TaskSpec

__all__ = ["SavedTask", "save_task"]

_VERSION_FILE: Final = re.compile(r"v([1-9][0-9]*)\.yaml")


class SavedTask(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    path: Path
    history_path: Path
    spec_hash: str
    created: bool  # False when the spec was already the latest version


class _NoAliasDumper(yaml.SafeDumper):
    """The loader refuses YAML aliases, so a shared list is written out each time."""

    @override
    def ignore_aliases(self, data: object) -> bool:
        return True


def _render(spec: TaskSpec) -> bytes:
    data = spec.model_dump(mode="json", by_alias=True)
    for key in ("input_schema", "output_schema"):
        data[key] = {name: value for name, value in data[key].items() if name != "$defs"}
    # `$defs/money` is left out: the loader adds it again.
    return yaml.dump(data, Dumper=_NoAliasDumper, sort_keys=False, allow_unicode=True).encode()


def _latest(history: Path) -> Path | None:
    found = {
        int(match[1]): path
        for path in history.glob("v*.yaml")
        if (match := _VERSION_FILE.fullmatch(path.name))
    }
    return found[max(found)] if found else None


def _read(data: bytes, task: str, label: str) -> TaskSpec:
    """Load the file called `label`, so that an error names the file it is about."""
    try:
        return load_task_text(data.decode("utf-8"), task)
    except UnicodeDecodeError:  # `from None`: the decode error holds the file's bytes
        message = f"{label} is not UTF-8 text."
        issue = TaskSpecIssue(path="", code="yaml_syntax", message=message)
        raise TaskSpecError(ErrorCode.E_TASK_SPEC_INVALID, message, [issue]) from None
    except TaskSpecError as err:
        raise TaskSpecError(err.code, f"{label} is not a valid task spec.", err.issues) from err


def _write_version(path: Path, data: bytes) -> None:
    """Create a history file. One that exists is never replaced."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        handle = path.open("xb")
    except FileExistsError as err:
        message = f"history/{path.name} was written by another save. Save the task again."
        raise SubledgerError(ErrorCode.E_VALIDATION, message) from err
    try:
        with handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        path.unlink(missing_ok=True)  # half a file would block every later save
        raise
    path.chmod(0o444)  # read-only; on Windows this sets the read-only attribute


def save_task(project_root: Path, spec: TaskSpec) -> SavedTask:
    """Write `tasks/<name>/task.yaml` and `history/v<version>.yaml` (REQ-003-23).

    An unchanged spec writes no new version. A changed spec needs a higher version than the
    latest one, else `TaskSpecError` with `version_not_incremented`. A version in `task.yaml`
    with no history file counts as saved, and gets its file before a new one is written. A
    `task.yaml` that differs from the latest version in more than comments and layout raises
    `E_VALIDATION`, and nothing is written.
    """
    folder = project_root / "tasks" / spec.name
    current = folder / "task.yaml"
    history = folder / "history"
    data = _render(spec)
    new_hash = spec_hash(load_task_text(data.decode(), spec.name))  # invalid: nothing is written

    on_disk = current.read_bytes() if current.is_file() else None
    edited = None if on_disk is None else _read(on_disk, spec.name, "task.yaml")
    unsaved = edited is not None and not (history / f"v{edited.version}.yaml").exists()

    base = _latest(history)
    previous = None if base is None else _read(base.read_bytes(), spec.name, f"history/{base.name}")
    if edited is not None and unsaved and (previous is None or edited.version > previous.version):
        base, previous = current, edited  # written by hand or copied in: it is the latest
    history_path = history / f"v{spec.version}.yaml"

    # Before any write: a save must not replace an edit that no history file holds.
    differs = (
        edited is not None and previous is not None and spec_hash(edited) != spec_hash(previous)
    )
    if base is not None and differs:
        message = (
            "task.yaml was edited by hand and differs from the latest version. Give it a "
            f"higher version, or restore it from history/{base.name}."
        )
        raise SubledgerError(ErrorCode.E_VALIDATION, message)

    if base is not None and previous is not None and spec_hash(previous) == new_hash:
        if not history_path.exists():
            _write_version(history_path, base.read_bytes())
        if on_disk is None:
            atomic_write_bytes(current, base.read_bytes())
        return SavedTask(path=current, history_path=history_path, spec_hash=new_hash, created=False)

    if previous is not None and spec.version <= previous.version:
        message = f"A changed spec needs a version above {previous.version}."
        issue = TaskSpecIssue(path="/version", code="version_not_incremented", message=message)
        raise TaskSpecError(ErrorCode.E_TASK_SPEC_INVALID, message, [issue])

    folder.mkdir(parents=True, exist_ok=True)
    if on_disk is not None and edited is not None and unsaved:
        _write_version(history / f"v{edited.version}.yaml", on_disk)
    # `task.yaml` goes first: after a crash the history is behind, and the next save completes it.
    atomic_write_bytes(current, data)
    _write_version(history_path, data)
    return SavedTask(path=current, history_path=history_path, spec_hash=new_hash, created=True)
