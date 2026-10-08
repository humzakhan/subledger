"""Explicit snapshot plus immutable-object backup and empty-target restoration."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import TYPE_CHECKING

from finlab.errors import FinlabError
from finlab.platforms.filesystem import (
    FILE_FLAGS, child_directory, component, digest_name, directory, hash_fd, regular, write_all,
)
from finlab.platforms.linux import VolumeGuard
from finlab.util import canonical_json

if TYPE_CHECKING:
    from finlab.store import LocalStore, StoreSession


def _copy(source: int, target: int, size: int, digest: str) -> None:
    import hashlib
    from finlab.platforms.filesystem import unchanged
    before = regular(source)
    h, total = hashlib.sha256(), 0
    while chunk := os.read(source, 1_048_576):
        total += len(chunk)
        if total > size:
            raise FinlabError("integrity_failure", "Backup object exceeds its declared size.")
        h.update(chunk)
        write_all(target, chunk)
    unchanged(before, os.fstat(source))
    if total != size or h.hexdigest() != digest:
        raise FinlabError("integrity_failure", "Backup object hash differs.")
    os.fchmod(target, 0o400)
    os.fsync(target)


def _empty_target(path: Path) -> None:
    component(path.name)
    with directory(path.parent) as parent:
        try:
            os.mkdir(path.name, 0o700, dir_fd=parent)
            os.fsync(parent)
        except FileExistsError:
            with directory(path) as fd:
                if os.listdir(fd):
                    raise FinlabError("restore_target_not_empty", "Explicit destination must be empty.")


def create_backup(session: StoreSession, target: Path) -> dict:
    from finlab.store import _immutable_metadata, _verify_catalog
    session.guard(write=True)
    target = target.absolute()
    if target.is_relative_to(session.config.storage.root.absolute()):
        raise FinlabError("invalid_backup_target", "Backup destination must be outside the active store.")
    if any(row["status"] in {"prepared", "running"} for row in session.attempts()):
        raise FinlabError("recovery_required", "Recover unfinished attempts before backup.")
    # Inspect destination filesystem without claiming encryption or permissions.
    fictional = session.config.runtime.model_copy(update={"profile": "fictional_development"})
    storage = session.config.storage.model_copy(update={"mode": "directory", "root": target,
                                                      "mount_root": None, "expected_volume_id": None})
    target_guard = VolumeGuard(session.config.model_copy(update={"runtime": fictional, "storage": storage}))
    target_guard.inspect(write=True)
    _empty_target(target)
    with directory(target) as fd:
        if os.listdir(fd):
            raise FinlabError("backup_target_not_empty", "Backup destination must be empty.")
        destination = sqlite3.connect(f"/proc/self/fd/{fd}/manifest.sqlite3")
        try:
            session._db.backup(destination)
            destination.commit()
            destination.execute("PRAGMA journal_mode=DELETE")
            _verify_catalog(destination)
            rows = destination.execute("SELECT sha256,size_bytes FROM objects ORDER BY sha256").fetchall()
            for digest, size in rows:
                digest_name(digest)
                session.guard()
                target_guard.inspect(write=True)
                with child_directory(fd, ("objects", "sha256", digest[:2]), create=True) as parent:
                    output = os.open(digest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent)
                    try:
                        with session._object_fd(digest) as source:
                            _copy(source, output, size, digest)
                    finally:
                        os.close(output)
                    os.fsync(parent)
        finally:
            destination.close()
        snapshot = os.open("manifest.sqlite3", FILE_FLAGS, dir_fd=fd)
        try:
            os.fsync(snapshot)
            manifest_sha256, manifest_bytes = hash_fd(snapshot, 268_435_456)
        finally:
            os.close(snapshot)
        _immutable_metadata(fd, "backup.json", canonical_json({"backup_version": "1", "store_marker": session._marker,
            "manifest_sha256": manifest_sha256, "manifest_bytes": manifest_bytes,
            "objects": len(rows), "working_files_included": False}))
        os.fsync(fd)
    return {"objects_copied": len(rows), "working_files_included": False}


def restore_store(store: LocalStore, backup: Path) -> dict:
    """No overwrite or silent repair: verify all input bytes, then restore empty root."""
    from finlab.store import SCHEMA_VERSION, _immutable_metadata, _metadata, _verify_catalog
    config = store.config
    guard = VolumeGuard(config)
    probe = guard.inspect(write=True)
    guard.require_operator()
    target = config.storage.root.absolute()
    backup = backup.absolute()
    if backup.is_relative_to(target) or target.is_relative_to(backup):
        raise FinlabError("invalid_backup_target", "Backup and restore roots must be disjoint.")
    with directory(backup) as source_fd:
        marker = _metadata(source_fd, "backup.json")
        old = marker.get("store_marker")
        if marker.get("backup_version") != "1" or not isinstance(old, dict):
            raise FinlabError("invalid_backup", "Backup completion marker is invalid.")
        if old.get("schema_version") != SCHEMA_VERSION or old.get("store_version") != "1":
            raise FinlabError("schema_mismatch", "Backup schema is unsupported.")
        component(old.get("dataset_id", ""))
        if config.storage.expected_dataset_id not in {None, old["dataset_id"]}:
            raise FinlabError("dataset_mismatch", "Restore dataset differs from configuration.")
        intended_binding = {"binding_version": "1", "dataset_id": old["dataset_id"],
                            "volume_id": probe["volume_id"]}
        # Preserve an old-volume binding. A new sidecar pathname is an explicit
        # operator migration choice; refuse conflicts before mutating the target.
        with directory(config.storage.binding_file.parent) as binding_parent:
            try:
                existing_binding = _metadata(binding_parent, config.storage.binding_file.name)
            except FileNotFoundError:
                pass
            else:
                if existing_binding != intended_binding:
                    raise FinlabError("restore_binding_conflict", "Choose a new binding sidecar path before restoring to another volume.")
        descriptor = os.open("manifest.sqlite3", FILE_FLAGS, dir_fd=source_fd)
        try:
            regular(descriptor, single_link=True)
            actual_hash, actual_size = hash_fd(descriptor, 268_435_456)
            if (actual_hash != marker.get("manifest_sha256")
                    or actual_size != marker.get("manifest_bytes")):
                raise FinlabError("integrity_failure", "Backup database hash differs from its completion marker.")
        finally:
            os.close(descriptor)
        snapshot = sqlite3.connect(f"file:/proc/self/fd/{source_fd}/manifest.sqlite3?mode=ro&immutable=1", uri=True)
        try:
            if snapshot.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
                raise FinlabError("schema_mismatch", "Backup manifest schema is unsupported.")
            if snapshot.execute("PRAGMA quick_check").fetchall() != [("ok",)] or snapshot.execute("PRAGMA foreign_key_check").fetchone():
                raise FinlabError("integrity_failure", "Backup manifest is inconsistent.")
            _verify_catalog(snapshot)
            if snapshot.execute("SELECT 1 FROM attempts WHERE status IN ('prepared','running') LIMIT 1").fetchone():
                raise FinlabError("invalid_backup", "Backup contains unfinished worker attempts.")
            rows = snapshot.execute("SELECT sha256,size_bytes FROM objects ORDER BY sha256").fetchall()
            if marker.get("objects") != len(rows):
                raise FinlabError("invalid_backup", "Backup object inventory differs.")
            for digest, size in rows:
                digest_name(digest)
                with child_directory(source_fd, ("objects", "sha256", digest[:2])) as parent:
                    obj = os.open(digest, FILE_FLAGS, dir_fd=parent)
                    try:
                        if hash_fd(obj, size) != (digest, size):
                            raise FinlabError("integrity_failure", "Backup object failed verification.")
                    finally:
                        os.close(obj)
            guard.inspect(write=True)
            _empty_target(target)
            with directory(target) as target_fd:
                if os.listdir(target_fd):
                    raise FinlabError("restore_target_not_empty", "Restore destination must be empty.")
                lock = os.open("coordinator.lock", os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=target_fd)
                try:
                    store._lock(lock, write=True)
                    for parts in (("objects", "sha256"), ("staging",), ("review", "work"), ("pilot-input",), ("exports",), ("reports",)):
                        with child_directory(target_fd, parts, create=True):
                            pass
                    for digest, size in rows:
                        guard.inspect(write=True)
                        with child_directory(source_fd, ("objects", "sha256", digest[:2])) as source_parent:
                            with child_directory(target_fd, ("objects", "sha256", digest[:2]), create=True) as destination_parent:
                                src = os.open(digest, FILE_FLAGS, dir_fd=source_parent)
                                dst = os.open(digest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=destination_parent)
                                try:
                                    _copy(src, dst, size, digest)
                                finally:
                                    os.close(src)
                                    os.close(dst)
                                os.fsync(destination_parent)
                    destination = sqlite3.connect(f"/proc/self/fd/{target_fd}/manifest.sqlite3")
                    try:
                        snapshot.backup(destination)
                        destination.commit()
                    finally:
                        destination.close()
                    db_fd = os.open("manifest.sqlite3", FILE_FLAGS, dir_fd=target_fd)
                    try:
                        os.fsync(db_fd)
                    finally:
                        os.close(db_fd)
                    restored = {**old, "volume_id": probe["volume_id"]}
                    guard.inspect(write=True)
                    _immutable_metadata(target_fd, "store.json", canonical_json(restored))
                    with directory(config.storage.binding_file.parent) as parent:
                        _immutable_metadata(parent, config.storage.binding_file.name, canonical_json(intended_binding))
                finally:
                    os.close(lock)
        finally:
            snapshot.close()
    return {"dataset_id": old["dataset_id"], "objects_restored": len(rows),
            "working_files_included": False, "export_objects_included": True}


def restore_backup(session: StoreSession, backup: Path) -> dict:
    raise FinlabError("restore_target_not_empty", "Restore through LocalStore.restore into an empty uninitialized target.")
