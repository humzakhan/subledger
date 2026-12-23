"""`fetch_model` with a stubbed network. No test downloads anything."""

import hashlib
import io
import re
import subprocess
import sys
import urllib.error
from email.message import Message
from pathlib import Path

import platformdirs
import pytest

import subledger
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.registry.fetch import OpenUrl, default_cache_dir, fetch_model
from subledger.registry.loader import Registry
from subledger.registry.models import ModelEntry
from subledger.storage.binding import user_cache_dir, user_data_dir

_REVISION = "b" * 40
_FILES = {"config.json": b'{"synthetic": true}', "1_Pooling/a b.json": b"{}"}


class _Hub:
    """Serves synthetic bytes by URL and records every request."""

    def __init__(self, files: dict[str, bytes]) -> None:
        base = f"https://huggingface.co/synthetic/model/resolve/{_REVISION}/"
        self.files = {base + name.replace(" ", "%20"): data for name, data in files.items()}
        self.requests: list[str] = []

    def __call__(self, url: str) -> io.BytesIO:
        self.requests.append(url)
        if url not in self.files:
            raise urllib.error.URLError("offline")
        return io.BytesIO(self.files[url])


def _registry(**changes: object) -> Registry:
    fields: dict[str, object] = {
        "id": "synthetic-model",
        "family": "synthetic",
        "kind": "embedding",
        "shapes": ["classify"],
        "source": "hf:synthetic/model",
        "revision": _REVISION,
        "file_sha256": {n: hashlib.sha256(d).hexdigest() for n, d in _FILES.items()},
        "params_total": 10,
        "params_active": None,
        "licence": "Apache-2.0",
        "licence_url": None,
        "memory_mb": {"q4": 1},
        "verified": True,
        "verified_on": "2026-12-23",
    }
    return Registry((ModelEntry.model_validate(fields | changes),))


def _refusal(registry: Registry, cache: Path, hub: OpenUrl) -> ErrorCode:
    with pytest.raises(SubledgerError) as caught:
        fetch_model(registry, "synthetic-model", cache_dir=cache, open_url=hub)
    return caught.value.code


def _answers(status: int) -> OpenUrl:
    def refuse(url: str) -> io.BytesIO:
        raise urllib.error.HTTPError(url, status, "synthetic", Message(), None)

    return refuse


class _Cut(io.BytesIO):
    """A response whose connection closed before the announced length arrived."""

    length = 7


def _link_directory(link: Path, target: Path) -> None:
    """A symlinked directory, or on Windows a junction, which needs no privilege."""
    if sys.platform == "win32":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True)
    else:
        link.symlink_to(target, target_is_directory=True)


def _check_errors(tmp_path: Path) -> None:
    """The error code of each way a download fails, and nothing left in `.partial`."""
    for status, code in (
        (400, ErrorCode.E_VALIDATION),
        (404, ErrorCode.E_VALIDATION),
        (429, ErrorCode.E_BACKEND_TRANSIENT),
        (499, ErrorCode.E_VALIDATION),
        (500, ErrorCode.E_BACKEND_TRANSIENT),
        (503, ErrorCode.E_BACKEND_TRANSIENT),
    ):
        assert _refusal(_registry(), tmp_path / "status", _answers(status)) is code, status
    cut = _Cut
    assert (
        _refusal(_registry(), tmp_path / "cut", lambda _: cut(b"{"))
        is ErrorCode.E_BACKEND_TRANSIENT
    )

    # A local write error is not a network error: a directory sits where the file belongs.
    blocked = tmp_path / "blocked"
    (blocked / "synthetic-model" / _REVISION / "config.json").mkdir(parents=True)
    with pytest.raises(OSError, match=r"config\.json"):
        fetch_model(_registry(), "synthetic-model", cache_dir=blocked, open_url=_Hub(_FILES))
    for name in ("status", "cut", "blocked"):
        assert list((tmp_path / name / ".partial").iterdir()) == [], name


def _check_user_cache_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The `storage` helper is the `platformdirs` cache directory, apart from the data one."""
    local = tmp_path / "cache-home"
    for name in ("LOCALAPPDATA", "WIN_PD_OVERRIDE_LOCAL_APPDATA", "XDG_CACHE_HOME"):
        monkeypatch.setenv(name, str(local))
    assert user_cache_dir("subledger") == Path(platformdirs.user_cache_dir("subledger"))
    assert user_cache_dir("subledger").is_relative_to(local)
    assert user_cache_dir("subledger") != user_data_dir()


def _check_cache_location(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """`$SUBLEDGER_MODEL_CACHE` when set, otherwise the user cache directory from `storage`."""
    monkeypatch.delenv("SUBLEDGER_MODEL_CACHE", raising=False)
    assert default_cache_dir() == user_cache_dir("subledger") / "models"

    chosen = tmp_path / "chosen"
    monkeypatch.setenv("SUBLEDGER_MODEL_CACHE", str(chosen))
    result = fetch_model(_registry(), "synthetic-model", open_url=_Hub(_FILES))
    assert result.directory == chosen / "synthetic-model" / _REVISION


def test_req_010_14_fetch_pinned_and_hashed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-010-14: `subledger model fetch <id>` MUST download a verified entry at its pinned
    revision into a local cache, check each file against its SHA-256 in `file_sha256`
    (REQ-010-17) and refuse a file that differs or is not listed, send no project data, and be the
    only operation that downloads weights. The cache is `$SUBLEDGER_MODEL_CACHE` when set,
    otherwise `user_cache_dir("subledger")/models` from `storage`. A hash mismatch or an unlisted
    file MUST raise `E_CHECK_FAILED`; an HTTP 4xx other than 429 MUST raise `E_VALIDATION` (not
    retryable); a network failure, HTTP 429 or HTTP 5xx MUST raise `E_BACKEND_TRANSIENT`; a local
    write error MUST surface as itself. A failed fetch MUST leave no partial file in the cache."""
    cache = tmp_path / "cache"
    hub = _Hub(_FILES)
    result = fetch_model(_registry(), "synthetic-model", cache_dir=cache, open_url=hub)
    directory = cache / "synthetic-model" / _REVISION
    assert (result.directory, result.downloaded) == (directory, 2)
    assert {name: (directory / name).read_bytes() for name in _FILES} == _FILES
    # The requests hold the repository, the pinned revision and the file name, nothing else.
    assert sorted(hub.requests) == sorted(hub.files)

    hub.requests.clear()
    again = fetch_model(_registry(), "synthetic-model", cache_dir=cache, open_url=hub)
    assert (again.downloaded, hub.requests) == (0, [])

    # A file the registry does not list is refused.
    (directory / "modeling_custom.py").write_bytes(b"")
    assert _refusal(_registry(), cache, hub) is ErrorCode.E_CHECK_FAILED
    (directory / "modeling_custom.py").unlink()

    # So is a linked directory it does not list, even an empty one.
    (tmp_path / "elsewhere").mkdir()
    _link_directory(directory / "plugins", tmp_path / "elsewhere")
    assert _refusal(_registry(), cache, hub) is ErrorCode.E_CHECK_FAILED

    _check_errors(tmp_path)
    _check_user_cache_dir(tmp_path, monkeypatch)
    _check_cache_location(tmp_path, monkeypatch)

    # A file that differs is refused and leaves nothing behind.
    other = tmp_path / "other"
    wrong = _Hub(_FILES | {"config.json": b"tampered"})
    assert _refusal(_registry(), other, wrong) is ErrorCode.E_CHECK_FAILED
    assert not (other / "synthetic-model" / _REVISION / "config.json").exists()
    assert list((other / ".partial").iterdir()) == []

    assert _refusal(_registry(), tmp_path / "offline", _Hub({})) is ErrorCode.E_BACKEND_TRANSIENT
    assert _refusal(_registry(file_sha256={}), other, hub) is ErrorCode.E_CHECK_FAILED
    escape = {"../escape": "0" * 64}
    assert _refusal(_registry(file_sha256=escape), other, hub) is ErrorCode.E_VALIDATION
    assert _refusal(_registry(revision="main"), other, hub) is ErrorCode.E_VALIDATION
    assert _refusal(_registry(verified=False), other, hub) is ErrorCode.E_MODEL_UNVERIFIED

    # No other module of the package can download.
    package = Path(subledger.__file__).parent
    download = re.compile(r"urllib\.request|huggingface_hub|snapshot_download|hf_hub_download")
    found = [
        path.relative_to(package).as_posix()
        for path in package.rglob("*.py")
        if download.search(path.read_text(encoding="utf-8"))
    ]
    assert found == ["registry/fetch.py"]
