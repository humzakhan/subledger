"""Bounded, nonblocking lifecycle signals on precreated fixed file inodes.

The coordinator binds only ready/done writable and go read-only into the worker.
Flock supplies writer/reader atomicity for the protocol, not worker trust:
malformed, oversized or changing frames refuse the job, and outputs remain
untrusted until the recorded cgroup has terminated.
"""

from __future__ import annotations

import fcntl
import os
from pathlib import Path

from finlab.errors import FinlabError
from finlab.platforms.filesystem import FILE_FLAGS, decode_json, directory, read_fd, regular, write_all
from finlab.util import canonical_json

CONTROL_LIMIT = 4096


def read_control(path: Path) -> dict | None:
    """Empty/busy means pending; a malformed or oversized frame refuses the job."""
    with directory(path.parent) as parent:
        fd = os.open(path.name, FILE_FLAGS, dir_fd=parent)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                return None
            info = regular(fd, single_link=True)
            if info.st_size == 0:
                return None
            if info.st_size > CONTROL_LIMIT:
                raise FinlabError("worker_control_limit", "Worker lifecycle signal exceeds its byte bound.")
            try:
                return decode_json(read_fd(fd, CONTROL_LIMIT))
            except FinlabError as exc:
                raise FinlabError("worker_control_invalid", "Worker lifecycle signal is invalid or changed during read.") from exc
        finally:
            os.close(fd)


def write_control(path: Path, value: dict) -> None:
    """Write/fsync exactly one bounded JSON frame without replacing its inode."""
    payload = canonical_json(value)
    if len(payload) > CONTROL_LIMIT:
        raise FinlabError("worker_control_limit", "Lifecycle signal exceeds its byte bound.")
    with directory(path.parent) as parent:
        fd = os.open(path.name, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=parent)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise FinlabError("worker_control_busy", "Lifecycle signal is unexpectedly locked.") from exc
            if regular(fd, single_link=True).st_size != 0:
                raise FinlabError("worker_control_conflict", "Lifecycle signal has already been written.")
            write_all(fd, payload)
            os.fsync(fd)
        finally:
            os.close(fd)
