"""Atomic file writes (SPEC-002 section 1.5)."""

import contextlib
import os
import sys
import tempfile
from pathlib import Path

__all__ = ["atomic_write_bytes", "atomic_write_text"]


def atomic_write_bytes(path: Path, data: bytes, *, mode: int = 0o644) -> None:
    """Write to a temp file in the same directory, fsync, `os.replace`, fsync the directory."""
    directory = path.parent
    fd, temp_name = tempfile.mkstemp(dir=directory, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            if sys.platform != "win32":  # no POSIX mode bits, and no `os.fchmod` on 3.12
                os.fchmod(handle.fileno(), mode)
            os.fsync(handle.fileno())
        Path(temp_name).replace(path)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            Path(temp_name).unlink()
        raise
    if sys.platform != "win32":  # Windows cannot open a directory to fsync it
        dir_fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)


def atomic_write_text(path: Path, text: str, *, mode: int = 0o644) -> None:
    """Write UTF-8 text with the same guarantees as `atomic_write_bytes`."""
    atomic_write_bytes(path, text.encode("utf-8"), mode=mode)
