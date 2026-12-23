"""The one way to open a file that a caller named (REQ-001-37).

In an agent session (`SUBLEDGER_AGENT` is set) only a plain file inside the project directory and
outside the protected home is opened. The check runs on the open file itself, so a link swapped
after a check of the path cannot redirect a read or a write. Outside an agent session every path
the process can open is opened.

`root` is the project directory of the call. `store` is the protected store that the project is
bound to: pass it whenever a project is open. The per-user data directory is refused without it,
and so is the directory that `SUBLEDGER_PROTECTED_HOME` names. The caller of either function closes
the file.
"""

import os
import stat
import sys
from pathlib import Path
from typing import BinaryIO, Final

from subledger.core.errors import ErrorCode, SubledgerError

if sys.platform == "win32":
    import ctypes
    import msvcrt
elif sys.platform == "darwin":
    import fcntl

__all__ = ["open_caller_file", "open_caller_output"]

# Windows must not translate line endings. POSIX must not block on a FIFO before it is refused.
_FLAGS: Final = os.O_BINARY if sys.platform == "win32" else os.O_NONBLOCK


def _refusal() -> SubledgerError:
    return SubledgerError(
        ErrorCode.E_VALIDATION,
        "An agent session may not open this path.",
        "Use a plain file inside the project directory.",
    )


def _data_dirs() -> list[Path]:
    """Return every place that the per-user data directory of Subledger can be.

    Only `storage` may use the library that computes it, and `core` is below `storage`, so the
    places are listed here. A directory too many is refused too, which is harmless.
    """
    home = Path.home()
    if sys.platform == "win32":
        local = [os.environ.get("WIN_PD_OVERRIDE_LOCAL_APPDATA"), os.environ.get("LOCALAPPDATA")]
        bases = [*local, home / "AppData" / "Local"]
        return [Path(base, "subledger", "subledger") for base in bases if base]
    bases = [os.environ.get("XDG_DATA_HOME", "").strip(), home / ".local" / "share"]
    if sys.platform == "darwin":
        bases.append(home / "Library" / "Application Support")
    return [Path(base, "subledger").expanduser() for base in bases if base]


def _require_confined(real: Path, root: Path, store: Path | None) -> None:
    """Refuse `real`, a path with no links left, unless it is inside the project."""
    # A project never overlaps its protected store when it is created. The stores are checked
    # too, so one that was pointed into the project afterwards stays closed.
    named = (store, os.environ.get("SUBLEDGER_PROTECTED_HOME"))
    protected = [*_data_dirs(), *(Path(place) for place in named if place)]
    if not real.is_relative_to(root.resolve()) or any(
        real.is_relative_to(place.resolve()) for place in protected
    ):
        raise _refusal()


def _opened_path(fd: int) -> Path:
    """Return where the open file is, as the operating system reports it for the descriptor."""
    if sys.platform == "win32":
        final_path = ctypes.WinDLL("kernel32").GetFinalPathNameByHandleW
        final_path.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32]
        final_path.restype = ctypes.c_uint32
        buffer = ctypes.create_unicode_buffer(32768)  # the longest path Windows has
        length: int = final_path(msvcrt.get_osfhandle(fd), buffer, len(buffer), 0)
        if not 0 < length < len(buffer):
            raise _refusal()
        text = buffer.value
        if text.startswith("\\\\?\\UNC\\"):
            return Path("\\\\" + text.removeprefix("\\\\?\\UNC\\"))
        return Path(text.removeprefix("\\\\?\\"))
    if sys.platform == "darwin":
        raw = fcntl.fcntl(fd, fcntl.F_GETPATH, bytes(1024))  # 1024 is MAXPATHLEN
        return Path(os.fsdecode(raw.partition(b"\0")[0]))
    return Path(f"/proc/self/fd/{fd}").readlink()


def _check_opened(fd: int, root: Path, store: Path | None) -> None:
    """Refuse the open file unless it is one plain file inside the project."""
    status = os.fstat(fd)
    # A second hard link may be a name outside the project, so it is refused too.
    if not stat.S_ISREG(status.st_mode) or status.st_nlink != 1:
        raise _refusal()
    _require_confined(_opened_path(fd), root, store)


def _open_for_write(path: Path) -> tuple[int, bool]:
    """Open without truncating. The flag says whether this call created the file."""
    try:
        return os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _FLAGS, 0o644), True
    except FileExistsError:
        return os.open(path, os.O_WRONLY | _FLAGS), False


def open_caller_file(path: Path, root: Path, *, store: Path | None = None) -> BinaryIO:
    """Open a caller-named input file for reading.

    Raises `E_VALIDATION` in an agent session for a path that is not confined to `root`.
    """
    if "SUBLEDGER_AGENT" not in os.environ:
        return path.open("rb")
    target = path.resolve()
    _require_confined(target, root, store)  # nothing outside the project is opened at all
    fd = os.open(target, os.O_RDONLY | _FLAGS)
    try:
        _check_opened(fd, root, store)
    except BaseException:
        os.close(fd)
        raise
    return os.fdopen(fd, "rb")


def open_caller_output(path: Path, root: Path, *, store: Path | None = None) -> BinaryIO:
    """Open a caller-named output file for writing, and empty it.

    Raises `E_VALIDATION` in an agent session for a path that is not confined to `root`. No file
    is truncated or written before the check passes.
    """
    if "SUBLEDGER_AGENT" not in os.environ:
        return path.open("wb")
    target = path.resolve()
    _require_confined(target, root, store)  # so that no file is created outside the project
    fd, created = _open_for_write(target)
    try:
        _check_opened(fd, root, store)
    except BaseException as refused:
        # A new file gets here only through a link swapped in after the first check. Remove it.
        try:
            made = _opened_path(fd) if created else None
        except (OSError, SubledgerError) as err:
            raise refused from err  # the file cannot be located, so it cannot be removed
        finally:
            os.close(fd)
        if made is not None:
            made.unlink(missing_ok=True)
        raise
    os.ftruncate(fd, 0)
    return os.fdopen(fd, "wb")
