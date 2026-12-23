"""Read and write the files of a task folder through `core.inputs` (REQ-001-37).

A write goes to a new file beside the target, which `open_caller_output` checks while it is open,
and is then moved into place. So a reader never sees half a file, and no link is written through.
"""

import contextlib
import errno
import os
import secrets
import sys
import time
from pathlib import Path
from typing import BinaryIO, Final

from subledger.core.errors import SubledgerError
from subledger.core.inputs import open_caller_file, open_caller_output

if sys.platform == "linux":
    import ctypes

__all__ = ["read_task_bytes", "remove_stale_temps", "write_task_bytes"]

_STALE_AFTER: Final = 60.0  # seconds; a write moves its temporary file within a moment


def read_task_bytes(path: Path, *, root: Path, store: Path | None) -> bytes | None:
    """Return the bytes of a task file of the project `root`, or None when there is none.

    An agent session refuses a path that is not confined, whether or not the file exists.
    """
    try:
        with open_caller_file(path, root, store=store) as handle:
            return handle.read()
    except (FileNotFoundError, NotADirectoryError):  # the second: a folder that is a file
        return None


def remove_stale_temps(folder: Path, *, root: Path, store: Path | None) -> None:
    """Remove what an interrupted write of a history file left in `folder`.

    A temporary file with a second name belongs to a write that stopped after its link, and an
    agent session refuses a file with two names. One with a single name is removed once it is
    old, so that a save that is running keeps its file. A folder that an agent session may not
    write is refused, and nothing is removed.
    """
    temps = list(folder.glob(".v*.yaml.*.tmp"))
    if not temps:
        return
    read_task_bytes(folder / f".{secrets.token_hex(8)}", root=root, store=store)  # the check
    for temp in temps:
        with contextlib.suppress(FileNotFoundError):  # its own save removed it
            status = temp.lstat()
            if status.st_nlink > 1 or time.time() - status.st_mtime > _STALE_AFTER:
                temp.unlink()


def _open_new(temp: Path, *, root: Path, store: Path | None) -> BinaryIO:
    """Open the new file `temp` for writing, and make its folder when it is missing.

    A folder made here is checked like any other. When the check refuses it, what was made and
    is still empty is removed.
    """
    try:
        handle = open_caller_output(temp, root, store=store)
    except FileNotFoundError:  # the path passed the check: only its folder is missing
        handle = None
    missing = [folder for folder in (temp.parent, *temp.parent.parents) if not folder.exists()]
    temp.parent.mkdir(parents=True, exist_ok=True)
    if handle is not None:
        return handle
    try:
        return open_caller_output(temp, root, store=store)
    except SubledgerError:
        for folder in missing:  # the deepest first
            with contextlib.suppress(OSError):  # not empty, or not there
                folder.rmdir()
        raise


def _rename_to_free_name(temp: Path, path: Path) -> bool:
    """Rename with `RENAME_NOREPLACE`. False when this system or file system cannot."""
    if sys.platform != "linux":
        return False
    rename = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
    if rename is None:
        return False
    at_cwd, no_replace = -100, 1  # AT_FDCWD and RENAME_NOREPLACE
    done: int = rename(at_cwd, os.fsencode(temp), at_cwd, os.fsencode(path), no_replace)
    if done == 0:
        return True
    code = ctypes.get_errno()
    if code in (errno.EINVAL, errno.ENOSYS, errno.ENOTSUP):
        return False
    raise OSError(code, os.strerror(code), str(path))  # `FileExistsError` when the name is taken


def write_task_bytes(
    path: Path, data: bytes, *, root: Path, store: Path | None, exclusive: bool = False
) -> None:
    """Write a whole task file of the project `root`, making its folder when it is missing.

    With `exclusive`, a file that exists is left as it is and `FileExistsError` is raised.
    """
    temp = path.with_name(f".{path.name}.{secrets.token_hex(8)}.tmp")
    handle = _open_new(temp, root=root, store=store)
    try:
        with handle as out:
            out.write(data)
            out.flush()
            if sys.platform != "win32":  # the umask must not decide who can read a task file
                os.fchmod(out.fileno(), 0o644)
            os.fsync(out.fileno())
        if not exclusive:
            temp.replace(path)
        elif sys.platform == "win32":
            temp.rename(path)  # Windows never renames over a file
        elif not _rename_to_free_name(temp, path):
            path.hardlink_to(temp)  # POSIX renames over a file, but never links over one
    finally:
        temp.unlink(missing_ok=True)
    if sys.platform != "win32":  # Windows cannot open a directory to fsync it
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
