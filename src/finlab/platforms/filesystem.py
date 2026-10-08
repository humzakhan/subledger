"""Descriptor-relative filesystem operations for the Linux ext4 store."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from finlab.errors import FinlabError

COMPONENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,159}\Z")
DIGEST = re.compile(r"[0-9a-f]{64}\Z")
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC


def component(value: str) -> str:
    if not isinstance(value, str) or not COMPONENT.fullmatch(value) or value in {".", ".."}:
        raise FinlabError("invalid_path", "A path component is invalid.", exit_code=2)
    return value


def digest_name(value: str) -> str:
    if not isinstance(value, str) or not DIGEST.fullmatch(value):
        raise FinlabError("invalid_hash", "An object address is invalid.", exit_code=2)
    return value


@contextmanager
def directory(path: Path, *, create: bool = False) -> Iterator[int]:
    """Walk from / without following symlinks; never resolve untrusted paths."""
    path = path.absolute()
    fd = os.open("/", DIR_FLAGS)
    try:
        for part in path.parts[1:]:
            if part in {".", ".."}:
                raise FinlabError("invalid_path", "Path traversal is forbidden.")
            if create:
                try:
                    os.mkdir(part, 0o700, dir_fd=fd)
                    os.fsync(fd)
                except FileExistsError:
                    pass
            child = os.open(part, DIR_FLAGS, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


@contextmanager
def child_directory(root_fd: int, parts: tuple[str, ...], *, create: bool = False) -> Iterator[int]:
    fd = os.dup(root_fd)
    device = os.fstat(root_fd).st_dev
    try:
        for part in parts:
            component(part)
            if create:
                try:
                    os.mkdir(part, 0o700, dir_fd=fd)
                    os.fsync(fd)
                except FileExistsError:
                    pass
            child = os.open(part, DIR_FLAGS, dir_fd=fd)
            if os.fstat(child).st_dev != device:
                os.close(child)
                raise FinlabError("volume_mismatch", "A store subtree changed devices.")
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def regular(fd: int, *, single_link: bool = False) -> os.stat_result:
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or (single_link and info.st_nlink != 1):
        raise FinlabError("unsafe_file", "Expected a regular, safely linked file.")
    return info


def unchanged(before: os.stat_result, after: os.stat_result) -> None:
    keys = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns", "st_nlink")
    if any(getattr(before, key) != getattr(after, key) for key in keys):
        raise FinlabError("input_changed", "Input changed while being read.", exit_code=5)


def read_fd(fd: int, limit: int) -> bytes:
    if limit < 0:
        raise FinlabError("invalid_limit", "A byte limit must be nonnegative.", exit_code=2)
    before = regular(fd)
    if before.st_size > limit:
        raise FinlabError("size_limit", "Input exceeds the configured byte limit.", exit_code=5)
    chunks = []
    total = 0
    while chunk := os.read(fd, min(1_048_576, limit - total + 1)):
        total += len(chunk)
        if total > limit:
            raise FinlabError("size_limit", "Input exceeds the configured byte limit.", exit_code=5)
        chunks.append(chunk)
    unchanged(before, os.fstat(fd))
    return b"".join(chunks)


def read_path(path: Path, limit: int) -> bytes:
    with directory(path.parent) as parent:
        fd = os.open(path.name, FILE_FLAGS, dir_fd=parent)
        try:
            return read_fd(fd, limit)
        finally:
            os.close(fd)


def read_json_path(path: Path, limit: int = 1_048_576) -> dict:
    return decode_json(read_path(path, limit))


def decode_json(payload: bytes) -> dict:
    def pairs(items: list[tuple[str, object]]) -> dict:
        value = {}
        for key, item in items:
            if key in value:
                raise ValueError("duplicate_key")
            value[key] = item
        return value

    def nonfinite(_: str) -> None:
        raise ValueError("nonfinite_number")

    try:
        value = json.loads(payload, object_pairs_hook=pairs, parse_constant=nonfinite)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise FinlabError("invalid_metadata", "Metadata is not valid JSON.") from exc
    if not isinstance(value, dict):
        raise FinlabError("invalid_metadata", "Metadata must be a JSON object.")
    return value


def write_all(fd: int, payload: bytes) -> None:
    view = memoryview(payload)
    while view:
        written = os.write(fd, view)
        if written <= 0:
            raise FinlabError("storage_io", "An artifact write could not complete.")
        view = view[written:]


def hash_fd(fd: int, limit: int) -> tuple[str, int]:
    before = regular(fd)
    if before.st_size > limit:
        raise FinlabError("size_limit", "Input exceeds the configured byte limit.", exit_code=5)
    h = hashlib.sha256()
    size = 0
    while chunk := os.read(fd, 1_048_576):
        size += len(chunk)
        if size > limit:
            raise FinlabError("size_limit", "Input exceeds the configured byte limit.", exit_code=5)
        h.update(chunk)
    unchanged(before, os.fstat(fd))
    return h.hexdigest(), size
