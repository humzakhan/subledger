"""Save a task spec with an immutable copy of every version (SPEC-003 section 1.1)."""

import re
from pathlib import Path
from typing import Final, override

import yaml
from pydantic import BaseModel, ConfigDict

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.taskspec.files import read_task_bytes, remove_stale_temps, write_task_bytes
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


def _write_version(path: Path, data: bytes, *, root: Path, store: Path | None) -> None:
    """Create a history file. One that exists is never replaced."""
    try:
        write_task_bytes(path, data, root=root, store=store, exclusive=True)
    except FileExistsError as err:
        message = (
            f"history/{path.name} was written by another save, so nothing was written. Read it, "
            "then save with a higher version if the two differ."
        )
        raise SubledgerError(ErrorCode.E_VALIDATION, message) from err
    path.chmod(0o444)  # read-only; on Windows this sets the read-only attribute


def save_task(project_root: Path, spec: TaskSpec, *, store: Path | None = None) -> SavedTask:
    """Write `tasks/<name>/task.yaml` and `history/v<version>.yaml` (REQ-003-23).

    An unchanged spec writes no new version. A changed spec needs a higher version than the
    latest one, else `TaskSpecError` with `version_not_incremented`. A version in `task.yaml`
    with no history file counts as saved, and gets its file before `task.yaml` is written. A
    `task.yaml` that differs from the history file of its version in more than comments and
    layout raises `E_VALIDATION`, and nothing is written. `store` is the project's protected
    store: an agent session refuses a task file that leads there or out of the project
    (REQ-001-37).
    """
    folder = project_root / "tasks" / spec.name
    current = folder / "task.yaml"
    history = folder / "history"
    data = _render(spec)
    new_hash = spec_hash(load_task_text(data.decode(), spec.name))  # invalid: nothing is written

    on_disk = read_task_bytes(current, root=project_root, store=store)
    remove_stale_temps(history, root=project_root, store=store)  # before a history file is read
    edited = None if on_disk is None else _read(on_disk, spec.name, "task.yaml")
    base = _latest(history)
    previous = None
    if base is not None:
        kept = read_task_bytes(base, root=project_root, store=store) or b""  # b"" fails to load
        previous = _read(kept, spec.name, f"history/{base.name}")
    unkept: Path | None = None  # the history file that the version in `task.yaml` still lacks
    if edited is not None:
        own = history / f"v{edited.version}.yaml"
        own_bytes = read_task_bytes(own, root=project_root, store=store)
        if own_bytes is None:
            unkept = own
            if previous is None or edited.version > previous.version:
                base, previous = current, edited  # written by hand or copied in: it is the latest
        elif spec_hash(_read(own_bytes, spec.name, f"history/{own.name}")) != spec_hash(edited):
            message = (
                f"task.yaml was edited by hand and differs from history/{own.name}. Give it a "
                "higher version, or restore it from that file."
            )
            raise SubledgerError(ErrorCode.E_VALIDATION, message)
    history_path = history / f"v{spec.version}.yaml"
    unchanged = previous is not None and spec_hash(previous) == new_hash

    if not unchanged and previous is not None and spec.version <= previous.version:
        message = f"A changed spec needs a version above {previous.version}."
        issue = TaskSpecIssue(path="/version", code="version_not_incremented", message=message)
        raise TaskSpecError(ErrorCode.E_TASK_SPEC_INVALID, message, [issue])

    if unkept is not None and on_disk is not None:
        _write_version(unkept, on_disk, root=project_root, store=store)
    if not unchanged:
        # The history file goes first and is created exclusively: the loser of a race between
        # two saves stops here. After a crash `task.yaml` is behind, and saving again completes it.
        _write_version(history_path, data, root=project_root, store=store)
        write_task_bytes(current, data, root=project_root, store=store)
    elif edited is None or spec_hash(edited) != new_hash:
        kept = read_task_bytes(history_path, root=project_root, store=store)
        write_task_bytes(current, kept or data, root=project_root, store=store)  # same content
    return SavedTask(
        path=current, history_path=history_path, spec_hash=new_hash, created=not unchanged
    )
