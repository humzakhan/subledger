"""The project lock of the data writers (SPEC-001: `.subledger/lock`, an advisory file lock).

`Project.lock` (REQ-001-25) is not built yet. This holds the same file, so it can replace this
module without changing what excludes what.
"""

import sys
import time
from collections.abc import Generator
from contextlib import contextmanager
from typing import Final

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.storage.project import Project

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl

__all__ = ["project_lock"]

_POLL_S: Final = 0.05


def _try_lock(descriptor: int) -> bool:
    try:
        if sys.platform == "win32":
            msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:  # another holder has it
        return False
    return True


@contextmanager
def project_lock(project: Project, timeout_s: float = 30) -> Generator[None]:
    """Hold the project for one writer. `E_PROJECT_LOCKED` after `timeout_s`.

    The lock ends when the file is closed, so a process that dies releases it.
    """
    path = project.root / ".subledger" / "lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab") as handle:
        handle.seek(0)  # Windows locks from the position, so every holder locks the first byte
        deadline = time.monotonic() + timeout_s
        while not _try_lock(handle.fileno()):
            if time.monotonic() >= deadline:
                message = "Another process is writing to this project."
                raise SubledgerError(ErrorCode.E_PROJECT_LOCKED, message)
            time.sleep(_POLL_S)
        yield
