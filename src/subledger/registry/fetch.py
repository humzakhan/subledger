"""The only download of model weights (REQ-010-14).

A request holds the repository, the pinned revision and the file name, and nothing about a
project. Every file must match the SHA-256 the registry lists for it, and the model directory must
hold no other file.
"""

import hashlib
import http.client
import os
import re
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager
from dataclasses import dataclass
from http import HTTPStatus
from pathlib import Path, PurePosixPath
from typing import Final, Protocol

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.registry.loader import COMMIT, Registry
from subledger.registry.models import ModelEntry
from subledger.storage.binding import user_cache_dir

__all__ = [
    "ByteStream",
    "FetchResult",
    "OpenUrl",
    "default_cache_dir",
    "fetch_model",
    "model_dir",
]


class ByteStream(Protocol):
    """An HTTP response body."""

    def read(self, size: int, /) -> bytes:
        """Return at most `size` bytes, b"" at the end."""
        ...


type OpenUrl = Callable[[str], AbstractContextManager[ByteStream]]

_HUB: Final = "https://huggingface.co"
_HF_SOURCE: Final = re.compile(r"hf:([A-Za-z0-9][\w.-]*/[A-Za-z0-9][\w.-]*)")
_CHUNK: Final = 1024 * 1024
_TIMEOUT_SECONDS: Final = 60


@dataclass(frozen=True, slots=True)
class FetchResult:
    """Where the model is, and how many files this call downloaded."""

    model_id: str
    directory: Path | None  # None for a built-in model, which has no files
    downloaded: int


def default_cache_dir() -> Path:
    """`$SUBLEDGER_MODEL_CACHE` when set, otherwise `models` in the user cache directory."""
    chosen = os.environ.get("SUBLEDGER_MODEL_CACHE")
    return Path(chosen) if chosen else user_cache_dir("subledger") / "models"


def model_dir(entry: ModelEntry, cache_dir: Path) -> Path:
    """The directory of one pinned revision. Only a commit hash names a directory."""
    if entry.revision is None or COMMIT.fullmatch(entry.revision) is None:
        message = f"Model {entry.id} has no pinned commit revision."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    return cache_dir / entry.id / entry.revision


def _open_url(url: str) -> AbstractContextManager[ByteStream]:
    request = urllib.request.Request(url, headers={"User-Agent": "subledger"})  # noqa: S310 - https
    return urllib.request.urlopen(request, timeout=_TIMEOUT_SECONDS)  # noqa: S310 - fixed https hub


def _safe_relative(name: str) -> PurePosixPath:
    """A listed path that cannot leave the model directory on any platform."""
    path = PurePosixPath(name)
    unsafe = "\\" in name or ":" in name or path.is_absolute() or ".." in path.parts
    if unsafe or str(path) != name or not path.parts:
        message = "The registry lists a file path that is not a plain relative path."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    return path


def _sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _refused(message: str) -> SubledgerError:
    hint = "Remove the file from the model cache and fetch again. If it fails again, report it."
    return SubledgerError(ErrorCode.E_CHECK_FAILED, message, hint)


def _download_failed(err: Exception, name: str) -> SubledgerError:
    """HTTP 4xx other than 429 will not change on a retry. Anything else on the network may."""
    if (
        isinstance(err, urllib.error.HTTPError)
        and HTTPStatus.BAD_REQUEST <= err.code < HTTPStatus.INTERNAL_SERVER_ERROR
        and err.code != HTTPStatus.TOO_MANY_REQUESTS
    ):
        message = f"The download of {name} was refused with HTTP {err.code}."
        hint = "Check the source and the pinned revision of the model in the registry."
        return SubledgerError(ErrorCode.E_VALIDATION, message, hint)
    return SubledgerError(ErrorCode.E_BACKEND_TRANSIENT, f"The download of {name} failed.")


def _chunks(url: str, name: str, open_url: OpenUrl) -> Iterator[bytes]:
    """The response body. Only errors of opening and reading it are translated: an error of the
    consumer is not raised inside this generator."""
    try:
        with open_url(url) as body:
            while chunk := body.read(_CHUNK):
                yield chunk
            # `http.client` ends a sized read early without an error when the connection drops.
            if getattr(body, "length", None):
                raise http.client.IncompleteRead(b"")
    except (OSError, http.client.HTTPException) as err:
        raise _download_failed(err, name) from err


def _download(  # noqa: PLR0913 - one call site, every value is needed
    url: str, name: str, target: Path, digest: str, *, staging: Path, open_url: OpenUrl
) -> None:
    """Stream to a temporary file in `staging`, then move it to `target` only if it matches."""
    staging.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(dir=staging)
    temp = Path(temp_name)
    found = hashlib.sha256()
    try:
        with os.fdopen(handle, "wb") as out:
            for chunk in _chunks(url, name, open_url):
                found.update(chunk)
                out.write(chunk)
        if found.hexdigest() != digest:
            raise _refused(f"Downloaded file {name} does not match its SHA-256.")
        target.parent.mkdir(parents=True, exist_ok=True)
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)


def fetch_model(
    registry: Registry,
    model_id: str,
    *,
    cache_dir: Path | None = None,
    open_url: OpenUrl = _open_url,
) -> FetchResult:
    """Put a verified model at its pinned revision into the cache and check every file."""
    entry = registry.resolve_for_job(model_id)
    if entry.source == "builtin":
        return FetchResult(entry.id, None, 0)
    source = _HF_SOURCE.fullmatch(entry.source)
    cache = default_cache_dir() if cache_dir is None else cache_dir
    directory = model_dir(entry, cache)
    if source is None or not entry.file_sha256:
        raise _refused(f"Model {entry.id} lists no source and files to check.")
    listed = {_safe_relative(name): digest for name, digest in entry.file_sha256.items()}
    present = directory.rglob("*") if directory.is_dir() else iter(())
    extra = [
        p
        for p in present
        # A link to a directory is not a plain directory: `rglob` does not list what it holds.
        if (p.is_symlink() or p.is_junction() or not p.is_dir())
        and p.relative_to(directory).as_posix() not in entry.file_sha256
    ]
    if extra:
        name = extra[0].relative_to(directory).as_posix()
        raise _refused(f"The model cache holds a file the registry does not list: {name}.")
    downloaded = 0
    for relative, digest in listed.items():
        target = directory / relative
        if target.is_file() and _sha256(target) == digest:
            continue
        name = relative.as_posix()
        url = f"{_HUB}/{source[1]}/resolve/{entry.revision}/{urllib.parse.quote(name)}"
        _download(url, name, target, digest, staging=cache / ".partial", open_url=open_url)
        downloaded += 1
    return FetchResult(entry.id, directory, downloaded)
