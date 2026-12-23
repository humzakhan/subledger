"""The controlling terminal that a person confirms on. No test opens a real one."""

from typing import TextIO

import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.scoring.console import open_console
from tests.scoring.conftest import FakeTty, NoStdin


def test_req_007_41_windows_console_only(monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-007-41: on Windows, `promote` MUST open the console devices `CONIN$` and `CONOUT$`,
    require the same typed text, never read stdin, and refuse `E_APPROVAL_REQUIRED` when either
    cannot be opened. With no console window nobody can type, so it refuses instead of waiting."""
    monkeypatch.setattr("sys.stdin", NoStdin())
    opened: list[tuple[str, str]] = []
    handles: list[FakeTty] = []

    def opener(name: str, mode: str) -> TextIO:
        opened.append((name, mode))
        handles.append(FakeTty("promote run_1\n"))
        return handles[-1]

    with open_console("win32", opener) as console:
        console.confirm("summary", "promote run_1")
    assert opened == [("CONIN$", "r"), ("CONOUT$", "w")]
    keyboard, screen = handles
    assert (keyboard.reads, screen.reads) == (1, 0)
    assert "summary" in screen.shown
    assert keyboard.closed
    assert screen.closed

    def never_opened(name: str, _mode: str) -> TextIO:
        raise AssertionError(f"{name} was opened")

    with (
        pytest.raises(SubledgerError) as windowless,
        open_console("win32", never_opened, lambda: False),
    ):
        pytest.fail("the console opened")
    assert windowless.value.code is ErrorCode.E_APPROVAL_REQUIRED

    for typed in ("promote run_2\n", "promote run_1 \n", " promote run_1\n", "y\n", ""):
        with (
            pytest.raises(SubledgerError) as wrong,
            open_console("win32", lambda _name, _mode, text=typed: FakeTty(text)) as console,
        ):
            console.confirm("summary", "promote run_1")
        assert wrong.value.code is ErrorCode.E_APPROVAL_REQUIRED, repr(typed)

    for missing in ("CONIN$", "CONOUT$"):

        def one_missing(name: str, _mode: str, gone: str = missing) -> TextIO:
            if name == gone:
                raise OSError("no console")
            return FakeTty("promote run_1\n")

        with pytest.raises(SubledgerError) as refused, open_console("win32", one_missing):
            pytest.fail("the console opened")
        assert refused.value.code is ErrorCode.E_APPROVAL_REQUIRED, missing
