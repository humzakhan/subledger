"""The controlling terminal that a person confirms on (SPEC-007 section 1.6, ADR-023).

The devices are opened by name, so a pipe on stdin or stdout cannot answer for a person. Nothing
here reads stdin.
"""

import ctypes
import sys
from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal, TextIO

from subledger.core.errors import ErrorCode, SubledgerError

__all__ = [
    "Console",
    "ConsoleWindow",
    "Opener",
    "console_window",
    "device_names",
    "open_console",
    "open_device",
]

Opener = Callable[[str, Literal["r", "w"]], TextIO]

# The window that Windows Terminal and other ConPTY hosts give a console. It is never visible.
_PSEUDO_CLASS: Final = "PseudoConsoleWindow"


def _required(message: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_APPROVAL_REQUIRED, message)


def device_names(platform: str) -> tuple[str, str]:
    """Return the keyboard and screen device names of a `sys.platform` value."""
    return ("CONIN$", "CONOUT$") if platform == "win32" else ("/dev/tty", "/dev/tty")


def open_device(name: str, mode: Literal["r", "w"]) -> TextIO:
    """Open a console device. Raise `OSError` when the process has none."""
    return Path(name).open(mode, encoding="utf-8")


@dataclass(frozen=True, slots=True)
class ConsoleWindow:
    """What Windows says about the console window of this process."""

    visible: bool
    class_name: str


def console_window() -> ConsoleWindow | None:
    """Return the console window of this Windows process, else None."""
    if sys.platform != "win32":
        return None
    get_window = ctypes.WinDLL("kernel32").GetConsoleWindow
    get_window.restype = ctypes.c_void_p
    handle = get_window()
    if handle is None:
        return None
    user32 = ctypes.WinDLL("user32")
    window = ctypes.c_void_p(handle)
    class_name = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(window, class_name, len(class_name))
    return ConsoleWindow(bool(user32.IsWindowVisible(window)), class_name.value)


def _can_type_into(window: ConsoleWindow | None) -> bool:
    """A process with no window, or a hidden one, still opens `CONIN$`, and its read never returns.

    A pseudo console's window is always hidden while a person types into the terminal that hosts it.
    """
    return window is not None and (window.visible or window.class_name == _PSEUDO_CLASS)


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
def open_console(
    platform: str | None = None,
    opener: Opener | None = None,
    window: Callable[[], ConsoleWindow | None] | None = None,
) -> Generator[Console]:
    """Open the controlling terminal, or raise `E_APPROVAL_REQUIRED`.

    The arguments default to this process's platform, `open_device` and `console_window`.
    """
    platform = platform or sys.platform
    opener = opener or open_device
    if platform == "win32" and not _can_type_into((window or console_window)()):
        raise _required("This process has no visible console for a person to type into.")
    keyboard, screen = device_names(platform)
    with _open(opener, keyboard, "r") as reader, _open(opener, screen, "w") as writer:
        yield Console(reader, writer)
