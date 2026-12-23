"""Process control for detached workers: start, lock-based liveness and tree kill (ADR-015).

Liveness is an exclusive file lock that the worker holds for its lifetime. The operating system
releases it however the process ends, so a reused process id cannot pass for a live worker.
Processes are started as new programs, never with `fork` alone.
"""

import contextlib
import os
import subprocess
import sys
import time
from collections.abc import Callable, Generator, Mapping, Sequence
from pathlib import Path
from typing import Final

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl
    import signal

__all__ = ["hold_lock", "is_locked", "spawn_detached", "terminate_tree"]

_POLL_SECONDS: Final = 0.02
_GRACE_SECONDS: Final = 2.0


def spawn_detached(
    argv: Sequence[str],
    *,
    log_path: Path,
    env: Mapping[str, str] | None = None,
    input_data: bytes | None = None,
) -> subprocess.Popen[bytes]:
    """Start `argv` in its own process group, apart from the caller's console or session.

    stdin holds `input_data`, or nothing. A program given input must read it first: a large one
    blocks this call until then. stdout and stderr append to `log_path`. The process outlives the
    caller.
    """
    environment = None if env is None else dict(env)
    stdin = subprocess.DEVNULL if input_data is None else subprocess.PIPE
    with log_path.open("ab") as log:
        if sys.platform == "win32":
            # CREATE_NO_WINDOW rather than DETACHED_PROCESS: a venv `python.exe` starts the real
            # interpreter as a child, which would open a console window of its own.
            flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
            process = subprocess.Popen(  # noqa: S603 - the caller builds argv, no shell
                list(argv),
                stdin=stdin,
                stdout=log,
                stderr=subprocess.STDOUT,
                env=environment,
                creationflags=flags,
            )
        else:
            process = subprocess.Popen(  # noqa: S603 - the caller builds argv, no shell
                list(argv),
                stdin=stdin,
                stdout=log,
                stderr=subprocess.STDOUT,
                env=environment,
                start_new_session=True,
            )
    if input_data is not None and process.stdin is not None:
        # A child that ended before it read shows that through its exit code.
        with contextlib.suppress(OSError), process.stdin as pipe:
            pipe.write(input_data)
    return process


def terminate_tree(
    pid: int, *, is_running: Callable[[], bool], grace_seconds: float = _GRACE_SECONDS
) -> None:
    """End a process started by `spawn_detached`, with every process it started.

    Call it only while `pid` is known to be that process. On POSIX the group gets SIGTERM, then
    SIGKILL once `is_running` is false or the grace period ends. Windows has no polite stop for a
    process without a console, so the tree is ended at once.
    """
    if pid <= 1 or pid == os.getpid():
        msg = "not a worker process id"
        raise ValueError(msg)
    if sys.platform == "win32":
        taskkill = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "System32" / "taskkill.exe"
        # A non-zero exit means the tree is already gone.
        subprocess.run(  # noqa: S603 - fixed arguments, no shell
            [str(taskkill), "/PID", str(pid), "/T", "/F"], capture_output=True, check=False
        )
        return
    _signal_group(pid, signal.SIGTERM)
    deadline = time.monotonic() + grace_seconds
    while is_running() and time.monotonic() < deadline:
        time.sleep(_POLL_SECONDS)
    _signal_group(pid, signal.SIGKILL)  # whatever in the group ignored SIGTERM


if sys.platform != "win32":

    def _signal_group(pgid: int, number: int) -> None:
        # macOS reports EPERM for a group that holds only zombies.
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(pgid, number)


def _try_lock(descriptor: int) -> bool:
    try:
        if sys.platform == "win32":
            msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


@contextlib.contextmanager
def hold_lock(path: Path, *, wait_seconds: float = 0.0) -> Generator[bool]:
    """Take the exclusive lock of `path` for the block. Yields False if another holder keeps it."""
    descriptor = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        deadline = time.monotonic() + wait_seconds
        while not (taken := _try_lock(descriptor)) and time.monotonic() < deadline:
            time.sleep(_POLL_SECONDS)
        try:
            yield taken
        finally:
            # POSIX releases on close. Windows wants the locked byte released first.
            if taken and sys.platform == "win32":
                msvcrt.locking(descriptor, msvcrt.LK_UNLCK, 1)
    finally:
        os.close(descriptor)


def is_locked(path: Path) -> bool:
    """Return True when a process holds the lock of `path`."""
    if not path.exists():
        return False
    with hold_lock(path) as taken:
        return not taken
