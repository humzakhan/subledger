"""Directory creation and name checks shared by the storage modules."""

from pathlib import Path

from subledger.core.errors import ErrorCode, SubledgerError

__all__ = ["private_mkdir", "safe_segment"]


def safe_segment(value: str) -> str:
    """Return `value` if it is one plain path segment, else `E_VALIDATION`."""
    if value in {"", ".", ".."} or any(mark in value for mark in ("/", "\\", "\0", ":")):
        raise SubledgerError(ErrorCode.E_VALIDATION, "A name is not a plain file name.")
    return value


def private_mkdir(path: Path) -> None:
    """Create `path` and its missing parents. Every directory created here is mode 0700."""
    if path.is_dir():
        return
    private_mkdir(path.parent)
    path.mkdir(mode=0o700, exist_ok=True)
    path.chmod(0o700)  # mkdir is subject to the umask
