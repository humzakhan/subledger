"""REQ-001-37: caller-named paths are confined in an agent session."""

import os
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from subledger.core import inputs
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.inputs import open_caller_file, open_caller_output
from subledger.storage.binding import user_data_dir

if sys.platform == "win32":
    import _winapi


def _link_dir(link: Path, target: Path) -> None:
    """A directory link that needs no privilege: a junction on Windows, a symlink elsewhere."""
    if sys.platform == "win32":
        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


def _swap_around_open(
    monkeypatch: pytest.MonkeyPatch, swap: Callable[[], None], restore: Callable[[], None]
) -> None:
    """Run `swap` before the next `os.open` and `restore` right after an open succeeds."""
    real_open = os.open
    swapped: list[bool] = []

    def racing_open(path: str | Path, flags: int, mode: int = 0o777) -> int:
        if not swapped:
            swap()
            swapped.append(True)
        fd = real_open(path, flags, mode)  # an open that raises keeps the swap for the retry
        monkeypatch.setattr(os, "open", real_open)
        restore()
        return fd

    monkeypatch.setattr(os, "open", racing_open)


def _refused(call: Callable[[], object]) -> None:
    with pytest.raises(SubledgerError) as caught:
        call()
    assert caught.value.code is ErrorCode.E_VALIDATION


def test_req_001_37_paths_confined(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-001-37: `core.inputs.open_caller_file(path, root)` (read) and its output twin
    `core.inputs.open_caller_output(path, root)` (write) MUST be the way every caller-named path
    is opened; with `SUBLEDGER_AGENT=1` each MUST refuse a path that, after links, is not inside
    the project directory and outside the protected home, MUST apply the check to the opened file,
    so a swapped link cannot redirect a read or a write, and the output twin MUST NOT truncate or
    write a file before the check passes."""
    root = tmp_path / "project"
    outside = tmp_path / "outside"
    for directory in (root / "in", root / "protected", outside):
        directory.mkdir(parents=True)
    (root / "in" / "data.csv").write_bytes(b"inside")
    (root / "protected" / "data.csv").write_bytes(b"sealed")
    (outside / "data.csv").write_bytes(b"secret")

    # Without the agent variable nothing is confined.
    monkeypatch.delenv("SUBLEDGER_AGENT", raising=False)
    with open_caller_file(outside / "data.csv", root) as handle:
        assert handle.read() == b"secret"
    with open_caller_output(outside / "new.txt", root) as handle:
        handle.write(b"ok")
    assert (outside / "new.txt").read_bytes() == b"ok"

    monkeypatch.setenv("SUBLEDGER_AGENT", "1")
    monkeypatch.setenv("SUBLEDGER_PROTECTED_HOME", str(root / "protected"))
    with open_caller_file(root / "in" / "data.csv", root) as handle:
        assert handle.read() == b"inside"
    with open_caller_output(root / "in" / "out.txt", root) as handle:
        handle.write(b"first\nsecond\n")
    with open_caller_output(root / "in" / "out.txt", root) as handle:
        handle.write(b"new\n")
    assert (root / "in" / "out.txt").read_bytes() == b"new\n"

    # Outside the project, through a link or inside the protected home: refused, nothing changes.
    _link_dir(root / "link", outside)
    os.link(outside / "data.csv", root / "in" / "hard.csv")
    for path in (
        outside / "data.csv",
        root / "in" / ".." / ".." / "outside" / "data.csv",
        root / "link" / "data.csv",
        root / "in" / "hard.csv",
        root / "protected" / "data.csv",
    ):
        _refused(lambda path=path: open_caller_file(path, root))
        _refused(lambda path=path: open_caller_output(path, root))
    _refused(lambda: open_caller_output(root / "link" / "made.txt", root))
    assert not (outside / "made.txt").exists()
    assert (outside / "data.csv").read_bytes() == b"secret"
    assert (root / "protected" / "data.csv").read_bytes() == b"sealed"

    # A link swapped in between the path check and the open is caught on the opened file.
    moved = root / "moved"
    (root / "in" / "hard.csv").unlink()

    def swap() -> None:
        (root / "in").rename(moved)
        _link_dir(root / "in", outside)

    def restore() -> None:
        if sys.platform == "win32":
            (root / "in").rmdir()
        else:
            (root / "in").unlink()
        moved.rename(root / "in")

    _swap_around_open(monkeypatch, swap, restore)
    _refused(lambda: open_caller_file(root / "in" / "data.csv", root))
    _swap_around_open(monkeypatch, swap, restore)
    _refused(lambda: open_caller_output(root / "in" / "data.csv", root))
    assert (outside / "data.csv").read_bytes() == b"secret"
    # A file that did not exist is removed again when the check fails.
    _swap_around_open(monkeypatch, swap, restore)
    _refused(lambda: open_caller_output(root / "in" / "fresh.txt", root))
    assert not (outside / "fresh.txt").exists()


def test_req_001_37_protected_places_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-001-37: an agent session MUST refuse a path that is not outside the protected home,
    which is the per-user data directory, or the store the project is bound to, whatever the
    environment says."""
    monkeypatch.setenv("SUBLEDGER_AGENT", "1")
    monkeypatch.delenv("SUBLEDGER_PROTECTED_HOME")

    # The store a project is bound to, wherever `project init` put it.
    root = tmp_path / "project"
    store = root / "vault"
    store.mkdir(parents=True)
    (store / "rows.jsonl").write_bytes(b"sealed")
    with open_caller_file(store / "rows.jsonl", root) as handle:
        assert handle.read() == b"sealed"
    _refused(lambda: open_caller_file(store / "rows.jsonl", root, store=store))
    _refused(lambda: open_caller_output(store / "rows.jsonl", root, store=store))
    assert (store / "rows.jsonl").read_bytes() == b"sealed"

    # The default per-user data directory, exactly where `storage` puts it. Nothing is opened:
    # a path that got through would raise FileNotFoundError instead.
    for name in ("LOCALAPPDATA", "WIN_PD_OVERRIDE_LOCAL_APPDATA", "XDG_DATA_HOME"):
        monkeypatch.delenv(name, raising=False)
    data = user_data_dir()
    _refused(lambda: open_caller_file(data / "bindings" / "absent.json", data.parent))

    # The same directory moved into the project by the environment.
    for name in ("LOCALAPPDATA", "WIN_PD_OVERRIDE_LOCAL_APPDATA", "XDG_DATA_HOME"):
        monkeypatch.setenv(name, str(root / "local"))
    data = user_data_dir()
    assert data.is_relative_to(root)
    data.mkdir(parents=True)
    (data / "binding.json").write_bytes(b"bound")
    _refused(lambda: open_caller_file(data / "binding.json", root))
    _refused(lambda: open_caller_output(data / "binding.json", root))
    assert (data / "binding.json").read_bytes() == b"bound"


def test_req_001_37_refusal_survives_a_failed_cleanup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-001-37: the output twin MUST NOT write a file before the check passes, and a check that
    cannot clean up still refuses, with the file closed."""
    monkeypatch.setenv("SUBLEDGER_AGENT", "1")
    root = tmp_path / "project"
    root.mkdir()
    seen: list[int] = []

    def opened_path(fd: int) -> Path:
        seen.append(fd)
        if len(seen) == 1:
            return tmp_path / "elsewhere"  # the check refuses the open file
        raise OSError("synthetic: the path of the open file is gone")

    monkeypatch.setattr(inputs, "_opened_path", opened_path)
    with pytest.raises(SubledgerError) as caught:
        open_caller_output(root / "new.txt", root)
    assert caught.value.code is ErrorCode.E_VALIDATION
    assert isinstance(caught.value.__cause__, OSError)
    assert len(seen) == 2
    with pytest.raises(OSError, match=r"Bad file descriptor|handle is invalid"):  # closed
        os.fstat(seen[-1])
