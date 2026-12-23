"""The controlling terminal that a person confirms on (SPEC-007 section 1.6, ADR-023).

The devices are opened by name, so a pipe on stdin or stdout cannot answer for a person. Nothing
here reads stdin.
"""

import sys
from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, TextIO

from subledger.core.errors import ErrorCode, SubledgerError

__all__ = ["Console", "Opener", "device_names", "open_console", "open_device"]

Opener = Callable[[str, Literal["r", "w"]], TextIO]


def _required(message: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_APPROVAL_REQUIRED, message)


def device_names(platform: str) -> tuple[str, str]:
    """Return the keyboard and screen device names of a `sys.platform` value."""
    return ("CONIN$", "CONOUT$") if platform == "win32" else ("/dev/tty", "/dev/tty")


def open_device(name: str, mode: Literal["r", "w"]) -> TextIO:
    """Open a console device. Raise `OSError` when the process has none."""
    return Path(name).open(mode, encoding="utf-8")


@dataclass(frozen=True, slots=True)
class Console:
    reader: TextIO
    writer: TextIO

    def confirm(self, summary: str, phrase: str) -> None:
        """Show `summary` and require the person to type exactly `phrase`.

        Raise `E_APPROVAL_REQUIRED` for any other text, for end of input and for a terminal that
        cannot be used.
        """
        try:
            self.writer.write(f"{summary}\nType '{phrase}' to confirm: ")
            self.writer.flush()
            typed = self.reader.readline()
        except (OSError, UnicodeError):
            raise _required("The terminal could not be used.") from None
        if typed.removesuffix("\n") != phrase:
            raise _required("The typed text did not match the confirmation text.")


def _open(opener: Opener, name: str, mode: Literal["r", "w"]) -> TextIO:
    try:
        return opener(name, mode)
    except OSError:
        raise _required("No terminal is available for a person to confirm on.") from None


@contextmanager
def open_console(platform: str | None = None, opener: Opener | None = None) -> Generator[Console]:
    """Open the controlling terminal, or raise `E_APPROVAL_REQUIRED`.

    `platform` and `opener` default to this process's platform and to `open_device`.
    """
    opener = opener or open_device
    keyboard, screen = device_names(platform or sys.platform)
    with _open(opener, keyboard, "r") as reader, _open(opener, screen, "w") as writer:
        yield Console(reader, writer)
