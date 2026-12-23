"""The one way to open a file that a caller named."""

from pathlib import Path
from typing import BinaryIO

__all__ = ["open_caller_file"]


def open_caller_file(path: Path, root: Path) -> BinaryIO:
    """Open a caller-named input file for reading. The caller closes it.

    `root` is the project directory of the call. Nothing is confined to it yet: every path the
    process can read is opened. REQ-001-37 adds the confinement of an agent session here.
    """
    return path.open("rb")
