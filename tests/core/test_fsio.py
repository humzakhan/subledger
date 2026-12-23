"""REQ-002-26: an interrupted atomic write changes nothing."""

import os
from pathlib import Path

import pytest

from subledger.core.fsio import atomic_write_bytes


def test_req_002_26_atomic_write_keeps_old_content(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-002-26: `atomic_write_bytes` MUST leave the previous file content intact and no temp
    file behind when the write is interrupted before `os.replace`."""
    directory = tmp_path / "records"
    directory.mkdir()
    target = directory / "record.json"
    atomic_write_bytes(target, b"old")

    def interrupt(fd: int) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(os, "fsync", interrupt)
    with pytest.raises(KeyboardInterrupt):
        atomic_write_bytes(target, b"new content")
    assert target.read_bytes() == b"old"
    assert [path.name for path in directory.iterdir()] == ["record.json"]
