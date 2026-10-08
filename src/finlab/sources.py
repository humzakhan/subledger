"""Finite explicit local-source imports with permission metadata; no crawlers."""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Literal

from pydantic import ValidationError

from finlab.config import SourceConfig
from finlab.contracts import PermissionRecord
from finlab.errors import FinlabError
from finlab.platforms.filesystem import DIR_FLAGS, FILE_FLAGS, directory, read_json_path, regular, unchanged
from finlab.store import StoreSession

MAX_ENTRIES = 10_000
MAX_DEPTH = 16


@dataclass(frozen=True)
class ImportSummary:
    source_id: str
    status: Literal["available", "unavailable", "partial"]
    imported: int = 0
    skipped: int = 0
    document_ids: tuple[str, ...] = ()
    issues: tuple[str, ...] = ()


def _files(fd: int, *, recursive: bool, counter: list[int], parts: tuple[str, ...] = ()) -> Iterator[tuple[int, str, str]]:
    if len(parts) > MAX_DEPTH:
        raise FinlabError("source_limit", "Source recursion exceeds its depth limit.", exit_code=5)
    before = os.fstat(fd)
    with os.scandir(fd) as entries:
        for entry in entries:
            counter[0] += 1
            if counter[0] > MAX_ENTRIES:
                raise FinlabError("source_limit", "Source enumeration exceeds its entry limit.", exit_code=5)
            info = entry.stat(follow_symlinks=False)
            if stat.S_ISLNK(info.st_mode):
                raise FinlabError("unsafe_source", "Source enumeration encountered a symlink.", exit_code=5)
            if stat.S_ISDIR(info.st_mode) and recursive:
                child = os.open(entry.name, DIR_FLAGS, dir_fd=fd)
                try:
                    unchanged(info, os.fstat(child))
                    yield from _files(child, recursive=True, counter=counter, parts=parts + (entry.name,))
                finally:
                    os.close(child)
            elif stat.S_ISREG(info.st_mode) and entry.name.lower().endswith(".pdf"):
                yield fd, entry.name, "/".join(parts + (entry.name,))
    unchanged(before, os.fstat(fd))


def import_source(session: StoreSession, source: SourceConfig, *, new_acquisition: bool = False) -> ImportSummary:
    """Hash-copy streams under the writer lock; summaries contain opaque IDs only."""
    session.guard(write=True)
    try:
        with directory(source.path.parent) as parent:
            info = os.stat(source.path.name, dir_fd=parent, follow_symlinks=False)
    except FileNotFoundError:
        return ImportSummary(source.source_id, "unavailable", issues=("source_unavailable",))
    except OSError as exc:
        raise FinlabError("source_unavailable", "Configured local source is unavailable.", exit_code=3) from exc
    if stat.S_ISLNK(info.st_mode):
        raise FinlabError("unsafe_source", "A source root must not be a symlink.", exit_code=5)
    try:
        permission = PermissionRecord.model_validate(read_json_path(source.permission_record))
    except (OSError, ValidationError) as exc:
        raise FinlabError("invalid_permission", "Cannot read a valid source permission record.", exit_code=6) from exc
    if permission.origin != source.kind or permission.access != "permitted":
        raise FinlabError("permission_denied", "Source origin or access permission does not allow import.", exit_code=6)
    if session.config.runtime.profile == "fictional_development" and source.kind not in {"fictional", "synthetic"}:
        raise FinlabError("unsafe_source_profile", "Fictional development accepts fictional sources only.", exit_code=6)
    document_ids = []
    skipped = 0
    issues = set()

    def acquire(parent: int, filename: str, relative: str) -> None:
        nonlocal skipped
        session.guard(write=True)
        fd = os.open(filename, FILE_FLAGS, dir_fd=parent)
        try:
            original = regular(fd)
            ref = session._publish_fd(fd, "application/pdf", session.config.limits.max_pdf_bytes)
            unchanged(original, os.stat(filename, dir_fd=parent, follow_symlinks=False))
        finally:
            os.close(fd)
        document_ids.append(session.register_document(ref, source, relative, permission, new_acquisition))

    try:
        if stat.S_ISREG(info.st_mode):
            if source.path.suffix.lower() != ".pdf":
                raise FinlabError("unsupported_source", "An explicit source file must be a PDF.", exit_code=5)
            with directory(source.path.parent) as parent:
                unchanged(info, os.stat(source.path.name, dir_fd=parent, follow_symlinks=False))
                acquire(parent, source.path.name, source.path.name)
        elif stat.S_ISDIR(info.st_mode):
            with directory(source.path) as root:
                unchanged(info, os.fstat(root))
                for parent, filename, relative in _files(root, recursive=source.recursive, counter=[0]):
                    try:
                        acquire(parent, filename, relative)
                    except FinlabError as exc:
                        if exc.code not in {"size_limit", "input_changed", "unsafe_file"}:
                            raise
                        skipped += 1
                        issues.add(exc.code)
                with directory(source.path) as current:
                    if (os.fstat(current).st_dev, os.fstat(current).st_ino) != (info.st_dev, info.st_ino):
                        raise FinlabError("input_changed", "Source root changed during import.", exit_code=5)
        else:
            raise FinlabError("unsafe_source", "Source root must be a regular file or directory.", exit_code=5)
    except FileNotFoundError as exc:
        raise FinlabError("input_changed", "Source changed during import.", exit_code=5) from exc
    return ImportSummary(source.source_id, "partial" if skipped else "available", len(document_ids), skipped,
                         tuple(dict.fromkeys(document_ids)), tuple(sorted(issues)))
