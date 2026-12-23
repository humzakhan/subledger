"""REQ-001-41: every tracked text file is LF, also after a Windows checkout."""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _git(*args: str) -> str:
    done = subprocess.run(
        ["git", *args], capture_output=True, text=True, encoding="utf-8", check=True, cwd=ROOT
    )
    return done.stdout


def test_req_001_41_lf_everywhere(tmp_path: Path) -> None:
    """REQ-001-41: `.gitattributes` MUST set `eol=lf` for every text file, and no tracked text
    file MUST contain a CR byte after a fresh checkout on Windows with `core.autocrlf=true`."""
    # A fresh checkout with the Windows settings, of what the index holds.
    checkout = f"{(tmp_path / 'checkout').as_posix()}/"
    windows = ["-c", "core.autocrlf=true", "-c", "core.eol=crlf"]
    _git(*windows, "checkout-index", "--all", f"--prefix={checkout}")

    # One record per file: "i/<eol> w/<eol> attr/<attributes>\t<path>".
    text_files = []
    for record in _git("ls-files", "--eol", "-z").split("\0"):
        if not record:
            continue
        info, _, name = record.partition("\t")
        index_eol, _, attributes = info.split(maxsplit=2)
        if index_eol == "i/-text" or "-text" in attributes.split():
            continue  # binary
        assert "eol=lf" in attributes, name
        text_files.append(name)

    assert "pyproject.toml" in text_files
    assert [name for name in text_files if b"\r" in (Path(checkout) / name).read_bytes()] == []
