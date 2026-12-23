"""Read and write the files of a task folder through `core.inputs` (REQ-001-37).

A write goes to a new file beside the target, which `open_caller_output` checks while it is open,
and is then moved into place. So a reader never sees half a file, and no link is written through.
"""

import os
import secrets
import sys
from pathlib import Path

from subledger.core.inputs import open_caller_file, open_caller_output

__all__ = ["read_task_bytes", "write_task_bytes"]


def read_task_bytes(path: Path, *, root: Path, store: Path | None) -> bytes | None:
    """Return the bytes of a task file of the project `root`, or None when there is none.

    An agent session refuses a path that is not confined, whether or not the file exists.
    """
    try:
        with open_caller_file(path, root, store=store) as handle:
            return handle.read()
    except FileNotFoundError:
        return None


def write_task_bytes(
    path: Path, data: bytes, *, root: Path, store: Path | None, exclusive: bool = False
) -> None:
    """Write a whole task file of the project `root`, making its folder when it is missing.

    With `exclusive`, a file that exists is left as it is and `FileExistsError` is raised.
    """
    temp = path.with_name(f".{path.name}.{secrets.token_hex(8)}.tmp")
    try:
        handle = open_caller_output(temp, root, store=store)
    except FileNotFoundError:
        handle = None  # the path passed the check: only its folder is missing
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with handle or open_caller_output(temp, root, store=store) as out:
            out.write(data)
            out.flush()
            if sys.platform != "win32":  # the umask must not decide who can read a task file
                os.fchmod(out.fileno(), 0o644)
            os.fsync(out.fileno())
        if not exclusive:
            temp.replace(path)
        elif sys.platform == "win32":
            temp.rename(path)  # Windows never renames over a file
        else:
            path.hardlink_to(temp)  # POSIX renames over a file, but never links over one
    finally:
        temp.unlink(missing_ok=True)
    if sys.platform != "win32":  # Windows cannot open a directory to fsync it
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
