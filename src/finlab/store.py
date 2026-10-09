"""Single-coordinator ext4 catalog and verified immutable objects.

Object durability precedes short SQLite transactions. These operations do not
claim a transaction spanning the filesystem and SQLite, or safe unplugging.
"""

from __future__ import annotations

import fcntl
import hashlib
import os
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
from typing import Iterator, TypeVar

from pydantic import BaseModel, ValidationError

from finlab.config import AppConfig, SourceConfig
from finlab.contracts import ArtifactRef, PermissionRecord, PermissionState, SourceObservation, StageResult
from finlab.errors import FinlabError, StorageUnavailable
from finlab.platforms.filesystem import (
    FILE_FLAGS, child_directory, component, decode_json, digest_name, directory, hash_fd,
    read_fd, read_json_path, regular, unchanged, write_all,
)
from finlab.platforms.linux import VolumeGuard
from finlab.util import canonical_json, identity, utc_now

SCHEMA_VERSION = 1
Model = TypeVar("Model", bound=BaseModel)
SCHEMA = """
CREATE TABLE objects (sha256 TEXT PRIMARY KEY, size_bytes INTEGER NOT NULL, media_type TEXT NOT NULL);
CREATE TABLE documents (document_id TEXT PRIMARY KEY, original_sha256 TEXT NOT NULL UNIQUE REFERENCES objects(sha256));
CREATE TABLE permissions (permission_id TEXT PRIMARY KEY, body TEXT NOT NULL);
CREATE TABLE observations (observation_id TEXT PRIMARY KEY, document_id TEXT NOT NULL REFERENCES documents(document_id), permission_id TEXT NOT NULL REFERENCES permissions(permission_id), body TEXT NOT NULL);
CREATE TABLE stages (stage_key TEXT PRIMARY KEY, document_id TEXT NOT NULL REFERENCES documents(document_id), body TEXT NOT NULL);
CREATE TABLE named (namespace TEXT NOT NULL, name TEXT NOT NULL, sha256 TEXT NOT NULL REFERENCES objects(sha256), PRIMARY KEY(namespace,name));
CREATE TABLE attempts (attempt_id TEXT PRIMARY KEY, unit TEXT NOT NULL UNIQUE, task TEXT NOT NULL, status TEXT NOT NULL, started_at TEXT NOT NULL, finished_at TEXT, reason TEXT);
CREATE TABLE bundles (bundle_key TEXT PRIMARY KEY, manifest_sha256 TEXT NOT NULL REFERENCES objects(sha256));
PRAGMA user_version=1;
"""


def _parse(model: type[Model], body: str) -> Model:
    if not isinstance(body, str) or len(body.encode("utf-8")) > 1_048_576:
        raise FinlabError("integrity_failure", "Catalog metadata exceeds its bound.")
    try:
        return model.model_validate(decode_json(body.encode("utf-8")))
    except (ValidationError, FinlabError) as exc:
        raise FinlabError("integrity_failure", "Catalog metadata violates its contract.") from exc


def _body(value: BaseModel) -> str:
    payload = canonical_json(value)
    if len(payload) > 1_048_576:
        raise FinlabError("size_limit", "Catalog metadata exceeds its byte limit.", exit_code=5)
    return payload.decode("utf-8")


def _safe_manifest_paths(root_fd: int) -> tuple[int, int]:
    fd = os.open("manifest.sqlite3", FILE_FLAGS, dir_fd=root_fd)
    try:
        info = regular(fd, single_link=True)
    finally:
        os.close(fd)
    for name in ("manifest.sqlite3-journal", "manifest.sqlite3-wal", "manifest.sqlite3-shm"):
        try:
            extra = os.open(name, FILE_FLAGS, dir_fd=root_fd)
        except FileNotFoundError:
            continue
        try:
            regular(extra, single_link=True)
            if name != "manifest.sqlite3-journal":
                raise FinlabError("recovery_required", "Unexpected WAL files require explicit recovery.")
        finally:
            os.close(extra)
    return info.st_dev, info.st_ino


def _verify_catalog(db: sqlite3.Connection) -> None:
    """Check embedded references as well as SQLite foreign keys."""
    for observation_id, document_id, original, permission_id, permission_body, body in db.execute(
        "SELECT o.observation_id,o.document_id,d.original_sha256,o.permission_id,p.body,o.body "
        "FROM observations o JOIN documents d USING(document_id) JOIN permissions p USING(permission_id)"
    ):
        observation = _parse(SourceObservation, body)
        if (observation.observation_id != observation_id or observation.document_id != document_id
                or observation.original_sha256 != original
                or observation.permission.permission_id != permission_id
                or observation.permission != _parse(PermissionRecord, permission_body)):
            raise FinlabError("integrity_failure", "Observation identity differs from its catalog relationship.")
    for key, body in db.execute("SELECT stage_key,body FROM stages"):
        stage = _parse(StageResult, body)
        if stage.stage_key != key:
            raise FinlabError("integrity_failure", "Stage identity differs from its catalog key.")
        for artifact in stage.artifacts.values():
            row = db.execute("SELECT sha256,size_bytes,media_type FROM objects WHERE sha256=?", (artifact.sha256,)).fetchone()
            if row is None or ArtifactRef(sha256=row[0], size_bytes=row[1], media_type=row[2]) != artifact:
                raise FinlabError("integrity_failure", "Stage has a missing or contradictory object reference.")


def _metadata(root_fd: int, name: str) -> dict:
    fd = os.open(name, FILE_FLAGS, dir_fd=root_fd)
    try:
        value = decode_json(read_fd(fd, 1_048_576))
    except FinlabError as exc:
        raise FinlabError("integrity_failure", "Store metadata is invalid.") from exc
    finally:
        os.close(fd)
    if not isinstance(value, dict):
        raise FinlabError("integrity_failure", "Store metadata is not an object.")
    return value


def _immutable_metadata(root_fd: int, name: str, payload: bytes) -> None:
    """Exclusive same-directory publication; never replace existing metadata."""
    temp = f"meta-{uuid.uuid4().hex}"
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=root_fd)
    try:
        write_all(fd, payload)
        os.fchmod(fd, 0o400)
        os.fsync(fd)
    finally:
        os.close(fd)
    try:
        try:
            os.link(temp, name, src_dir_fd=root_fd, dst_dir_fd=root_fd, follow_symlinks=False)
        except FileExistsError:
            existing = os.open(name, FILE_FLAGS, dir_fd=root_fd)
            try:
                if read_fd(existing, max(len(payload), 1_048_576)) != payload:
                    raise FinlabError("immutable_conflict", "Immutable metadata already differs.")
            finally:
                os.close(existing)
        os.fsync(root_fd)
    finally:
        os.unlink(temp, dir_fd=root_fd)
        os.fsync(root_fd)


def _connect(root_fd: int, *, write: bool, initialize: bool = False) -> sqlite3.Connection:
    """Linux proc-fd path anchors SQLite's database AND rollback journal parent."""
    if not initialize:
        _safe_manifest_paths(root_fd)
    if not write:
        try:
            os.stat("manifest.sqlite3-journal", dir_fd=root_fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise FinlabError("recovery_required", "Read-only access cannot recover a rollback journal.")
    try:
        db = sqlite3.connect(f"file:/proc/self/fd/{root_fd}/manifest.sqlite3?mode={'rwc' if initialize else 'rw' if write else 'ro'}",
                             uri=True, timeout=2, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=2000")
        if write:
            mode = db.execute("PRAGMA journal_mode=DELETE").fetchone()[0]
            db.execute("PRAGMA synchronous=FULL")
            if mode.lower() != "delete" or db.execute("PRAGMA synchronous").fetchone()[0] != 2:
                raise FinlabError("unsupported_sqlite", "Required SQLite durability settings are unavailable.")
        if not initialize and db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
            raise FinlabError("schema_mismatch", "Manifest schema requires explicit migration.")
        return db
    except (sqlite3.Error, FinlabError) as exc:
        if 'db' in locals():
            db.close()
        if isinstance(exc, FinlabError):
            raise
        raise FinlabError("integrity_failure", "Manifest cannot be opened safely.") from exc


class LocalStore:
    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def probe(self) -> dict:
        """Read-only mount inspection; no directory creation or automatic binding."""
        try:
            return VolumeGuard(self.config).inspect()
        except OSError as exc:
            raise StorageUnavailable("Cannot inspect storage identity.") from exc

    def initialize(self, bind: bool = False) -> dict:
        try:
            return self._initialize(bind=bind)
        except OSError as exc:
            raise StorageUnavailable("Storage initialization could not complete.") from exc
        except sqlite3.Error as exc:
            raise FinlabError("integrity_failure", "Manifest initialization could not complete.") from exc

    def _initialize(self, *, bind: bool) -> dict:
        guard = VolumeGuard(self.config)
        probe = guard.inspect(write=True)
        guard.require_operator()
        root = self.config.storage.root
        with directory(root, create=True) as root_fd:
            lock = os.open("coordinator.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC,
                           0o600, dir_fd=root_fd)
            try:
                regular(lock, single_link=True)
                self._lock(lock, write=True)
                guard.inspect(write=True)
                try:
                    marker = _metadata(root_fd, "store.json")
                except FileNotFoundError:
                    if set(os.listdir(root_fd)) != {"coordinator.lock"}:
                        raise FinlabError("initialization_incomplete", "Unmarked nonempty roots require an explicit recovery decision.")
                    marker = {"store_version": "1", "schema_version": SCHEMA_VERSION,
                              "dataset_id": uuid.uuid4().hex, "volume_id": probe["volume_id"],
                              "created_at": utc_now()}
                    expected = self.config.storage.expected_dataset_id
                    if expected is not None:
                        raise FinlabError("dataset_mismatch", "A bound configuration cannot initialize a new dataset.")
                    for parts in (("objects", "sha256"), ("staging",), ("review", "work"),
                                  ("pilot-input",), ("exports",), ("reports",)):
                        with child_directory(root_fd, parts, create=True):
                            pass
                    db = _connect(root_fd, write=True, initialize=True)
                    try:
                        db.executescript("BEGIN IMMEDIATE;\n" + SCHEMA + "\nCOMMIT;")
                    finally:
                        db.close()
                    os.fsync(root_fd)
                    _immutable_metadata(root_fd, "store.json", canonical_json(marker))
                self._check_marker(marker, probe)
                db = _connect(root_fd, write=True)
                db.close()
                if bind:
                    sidecar = {"binding_version": "1", "dataset_id": marker["dataset_id"],
                               "volume_id": marker["volume_id"]}
                    with directory(self.config.storage.binding_file.parent) as parent:
                        _immutable_metadata(parent, self.config.storage.binding_file.name, canonical_json(sidecar))
                return marker
            finally:
                os.close(lock)

    @staticmethod
    def _lock(fd: int, *, write: bool) -> None:
        try:
            fcntl.flock(fd, (fcntl.LOCK_EX if write else fcntl.LOCK_SH) | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise FinlabError("store_busy", "Another coordinator holds the store lock.", exit_code=3) from exc

    def _check_marker(self, marker: dict, probe: dict) -> None:
        if marker.get("store_version") != "1" or marker.get("schema_version") != SCHEMA_VERSION:
            raise FinlabError("schema_mismatch", "Store marker requires an explicit supported schema.")
        component(marker.get("dataset_id", ""))
        if "volume_id" not in marker:
            raise FinlabError("integrity_failure", "Store marker is missing volume identity.")
        expected = self.config.storage.expected_dataset_id
        if expected is not None and marker["dataset_id"] != expected:
            raise FinlabError("dataset_mismatch", "Dataset identity does not match configuration.")
        if self.config.storage.mode == "external_volume" and marker.get("volume_id") != probe["volume_id"]:
            raise FinlabError("volume_mismatch", "Dataset marker belongs to another volume.")

    def _require_binding(self, marker: dict) -> None:
        try:
            binding = read_json_path(self.config.storage.binding_file)
        except FileNotFoundError:
            storage = self.config.storage
            if storage.expected_dataset_id == marker["dataset_id"] and (
                storage.mode == "directory" or storage.expected_volume_id == marker["volume_id"]
            ):
                return
            raise FinlabError("storage_unbound", "Initialize with explicit binding before processing.") from None
        if binding.get("binding_version") != "1" or any(binding.get(key) != marker[key] for key in ("dataset_id", "volume_id")):
            raise FinlabError("dataset_mismatch", "Storage binding does not match the dataset marker.")

    @contextmanager
    def session(self, write: bool = True) -> Iterator[StoreSession]:
        guard = VolumeGuard(self.config)
        probe = guard.inspect(write=write)
        guard.require_operator()
        try:
            with directory(self.config.storage.root) as root_fd:
                lock = os.open("coordinator.lock", (os.O_RDWR if write else os.O_RDONLY) | os.O_NOFOLLOW | os.O_CLOEXEC,
                               dir_fd=root_fd)
                try:
                    regular(lock, single_link=True)
                    self._lock(lock, write=write)
                    marker = _metadata(root_fd, "store.json")
                    self._check_marker(marker, probe)
                    self._require_binding(marker)
                    guard.inspect(write=write, expected=marker["volume_id"])
                    db = _connect(root_fd, write=write)
                    try:
                        result = StoreSession(self.config, root_fd, db, guard, marker, write)
                        result.guard()
                        yield result
                    finally:
                        db.close()
                finally:
                    os.close(lock)
        except FileNotFoundError as exc:
            raise StorageUnavailable("Store is absent or not initialized.") from exc
        except sqlite3.Error as exc:
            raise FinlabError("integrity_failure", "Manifest operation failed; explicit recovery may be required.") from exc
        except ValidationError as exc:
            raise FinlabError("integrity_failure", "Catalog data violates its contract.") from exc
        except OSError as exc:
            raise StorageUnavailable("Storage I/O could not complete.") from exc

    def verify(self) -> dict:
        with self.session(write=False) as session:
            return session.verify()

    def recover(self, *, abandon_unavailable: list[str] | None = None) -> dict:
        with self.session() as session:
            return session.recover(abandon_unavailable=abandon_unavailable)

    def backup(self, target: Path) -> dict:
        with self.session() as session:
            return session.backup(target)

    def restore(self, backup: Path) -> dict:
        """Explicit restoration into an empty, uninitialized destination."""
        from finlab.platforms.backup import restore_store
        try:
            return restore_store(self, backup)
        except OSError as exc:
            raise StorageUnavailable("Backup or restore storage is unavailable.") from exc
        except (sqlite3.Error, ValidationError) as exc:
            raise FinlabError("integrity_failure", "Backup catalog is invalid.") from exc


class StoreSession:
    def __init__(self, config: AppConfig, root_fd: int, db: sqlite3.Connection,
                 volume: VolumeGuard, marker: dict, write: bool) -> None:
        self.config = config
        self._root_fd = root_fd
        self._db = db
        self._volume = volume
        self._marker = marker
        self._write = write
        self._anchor = os.fstat(root_fd)
        self._manifest_anchor = _safe_manifest_paths(root_fd)
        self._runtime_inventory: dict | None = None
        self._runtime_tools: dict[str, tuple[tuple[int, ...], str]] = {}
        self.cancellation_event: threading.Event | None = None
        self._owner_thread = threading.get_ident()
        self._receipt_dependencies: set[str] | None = None

    def track_receipt_dependencies(self) -> None:
        """Begin bounded command-local tracking; legacy sessions do not track."""
        self.guard()
        self._receipt_dependencies = set()

    def receipt_dependencies(self) -> list[str]:
        """Objects actually read, verified or durably published by this command."""
        self.guard()
        return sorted(self._receipt_dependencies or ())

    def _track_receipt_object(self, sha256: str) -> None:
        if self._receipt_dependencies is not None:
            if sha256 not in self._receipt_dependencies and len(self._receipt_dependencies) >= 4096:
                raise FinlabError("command_size_limit", "Command object dependencies exceed their bound.", exit_code=5)
            self._receipt_dependencies.add(sha256)

    def check_cancelled(self) -> None:
        """Cooperative request gate; cleanup/recovery writes remain permitted."""
        if self.cancellation_event is not None and self.cancellation_event.is_set():
            raise FinlabError("command_cancelled", "The command was cancelled.", exit_code=5)

    def require_worker_capacity(self) -> None:
        """Check available blocks on the anchored store, without reserving quota."""
        self.guard(write=True)
        self.check_cancelled()
        try:
            stats = os.fstatvfs(self._root_fd)
        except OSError:
            raise StorageUnavailable("Cannot inspect storage capacity.") from None
        reserve = self.config.limits.max_pdf_bytes + 4 * self.config.limits.max_worker_output_bytes
        if stats.f_bavail * stats.f_frsize < reserve:
            raise FinlabError("storage_capacity_low", "Storage lacks the worker safety reserve.", exit_code=3)

    def acquire_coordinator_lease(self) -> int:
        """Acquire a distinct lifetime lease; caller closes the returned fd.

        The short catalog/session lock remains separate. Operator review commands
        can write between requests while a second Temporal coordinator is refused.
        """
        self.guard(write=True)
        fd = os.open("temporal-worker.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW,
                     0o600, dir_fd=self._root_fd)
        try:
            regular(fd, single_link=True)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise FinlabError("coordinator_busy", "A dataset coordinator is already active.") from None
            os.fsync(fd)
            os.fsync(self._root_fd)
            return fd
        except BaseException:
            os.close(fd)
            raise

    def guard(self, *, write: bool = False) -> None:
        if threading.get_ident() != self._owner_thread:
            raise FinlabError("session_thread_mismatch", "Store access requires its owning thread.")
        if write and not self._write:
            raise FinlabError("readonly_session", "This session does not permit writes.")
        self._volume.inspect(write=write, expected=self._marker["volume_id"])
        with directory(self.config.storage.root) as current:
            info = os.fstat(current)
            if (info.st_dev, info.st_ino) != (self._anchor.st_dev, self._anchor.st_ino):
                raise StorageUnavailable("Store root changed during this session.")
        if _metadata(self._root_fd, "store.json") != self._marker:
            raise FinlabError("dataset_mismatch", "Dataset marker changed during this session.")
        if _safe_manifest_paths(self._root_fd) != self._manifest_anchor:
            raise FinlabError("integrity_failure", "Manifest inode changed during this session.")

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        self.guard(write=True)
        self._db.execute("BEGIN IMMEDIATE")
        try:
            yield self._db
            self.guard(write=True)
            self._db.execute("COMMIT")
        except BaseException:
            if self._db.in_transaction:
                self._db.execute("ROLLBACK")
            raise

    def _reference(self, sha256: str) -> ArtifactRef:
        digest_name(sha256)
        row = self._db.execute("SELECT * FROM objects WHERE sha256=?", (sha256,)).fetchone()
        if row is None:
            raise FinlabError("unknown_object", "Object is not present in the catalog.")
        return ArtifactRef(**dict(row))

    @contextmanager
    def _object_fd(self, sha256: str) -> Iterator[int]:
        self.guard()
        digest_name(sha256)
        try:
            with child_directory(self._root_fd, ("objects", "sha256", sha256[:2])) as parent:
                fd = os.open(sha256, FILE_FLAGS, dir_fd=parent)
                try:
                    regular(fd)
                    yield fd
                finally:
                    os.close(fd)
        except OSError as exc:
            raise FinlabError("integrity_failure", "A referenced object is absent or unsafe.") from exc

    def verify_object(self, sha256: str) -> ArtifactRef:
        ref = self._reference(sha256)
        with self._object_fd(sha256) as fd:
            actual, size = hash_fd(fd, ref.size_bytes)
        if actual != ref.sha256 or size != ref.size_bytes:
            raise FinlabError("integrity_failure", "A referenced object failed byte verification.")
        self._track_receipt_object(sha256)
        return ref

    def object_path(self, sha256: str) -> Path:
        self.verify_object(sha256)
        return self.config.storage.root / "objects" / "sha256" / sha256[:2] / sha256

    def read_bytes(self, sha256: str, max_bytes: int | None = None) -> bytes:
        ref = self._reference(sha256)
        limit = self.config.limits.max_worker_output_bytes if max_bytes is None else max_bytes
        with self._object_fd(sha256) as fd:
            payload = read_fd(fd, limit)
        if len(payload) != ref.size_bytes or hashlib.sha256(payload).hexdigest() != sha256:
            raise FinlabError("integrity_failure", "An object failed byte verification.")
        self._track_receipt_object(sha256)
        return payload

    def read_json(self, sha256: str) -> dict:
        try:
            value = decode_json(self.read_bytes(sha256))
        except FinlabError as exc:
            if exc.code != "invalid_metadata":
                raise
            raise FinlabError("invalid_artifact", "Artifact is not valid JSON.") from exc
        if not isinstance(value, dict):
            raise FinlabError("invalid_artifact", "Artifact must be a JSON object.")
        return value

    def _catalog_object(self, ref: ArtifactRef) -> ArtifactRef:
        with self._transaction() as db:
            row = db.execute("SELECT * FROM objects WHERE sha256=?", (ref.sha256,)).fetchone()
            if row is not None:
                existing = ArtifactRef(**dict(row))
                if existing.size_bytes != ref.size_bytes:
                    raise FinlabError("integrity_failure", "Object catalog metadata conflicts.")
                self._track_receipt_object(ref.sha256)
                return existing
            else:
                db.execute("INSERT INTO objects VALUES (?,?,?)", (ref.sha256, ref.size_bytes, ref.media_type))
        self._track_receipt_object(ref.sha256)
        return ref

    def _publish_fd(self, source: int, media_type: str, limit: int) -> ArtifactRef:
        self.guard(write=True)
        before = regular(source)
        if before.st_size > limit:
            raise FinlabError("size_limit", "Artifact exceeds byte limit.", exit_code=5)
        name = f"publish-{uuid.uuid4().hex}"
        with child_directory(self._root_fd, ("staging",)) as staging:
            destination = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                                  0o600, dir_fd=staging)
            h, total = hashlib.sha256(), 0
            try:
                while chunk := os.read(source, 1_048_576):
                    total += len(chunk)
                    if total > limit:
                        raise FinlabError("size_limit", "Artifact exceeds byte limit.", exit_code=5)
                    h.update(chunk)
                    write_all(destination, chunk)
                unchanged(before, os.fstat(source))
                if total != before.st_size:
                    raise FinlabError("input_changed", "Input byte count changed while being copied.", exit_code=5)
                os.fchmod(destination, 0o400)
                os.fsync(destination)
            finally:
                os.close(destination)
            ref = ArtifactRef(sha256=h.hexdigest(), size_bytes=total, media_type=media_type)
            self.guard(write=True)
            with child_directory(self._root_fd, ("objects", "sha256", ref.sha256[:2]), create=True) as parent:
                try:
                    os.link(name, ref.sha256, src_dir_fd=staging, dst_dir_fd=parent, follow_symlinks=False)
                except FileExistsError:
                    existing = os.open(ref.sha256, FILE_FLAGS, dir_fd=parent)
                    try:
                        actual, size = hash_fd(existing, total)
                        if actual != ref.sha256 or size != total:
                            raise FinlabError("integrity_failure", "An existing immutable object is corrupt.")
                    finally:
                        os.close(existing)
                os.fsync(parent)
            os.unlink(name, dir_fd=staging)
            os.fsync(staging)
        return self._catalog_object(ref)

    def publish_file(self, path: Path, media_type: str, max_bytes: int | None = None) -> ArtifactRef:
        limit = self.config.limits.max_worker_output_bytes if max_bytes is None else max_bytes
        with directory(path.parent) as parent:
            source = os.open(path.name, FILE_FLAGS, dir_fd=parent)
            try:
                original = regular(source)
                ref = self._publish_fd(source, media_type, limit)
                after = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
                unchanged(original, after)
                return ref
            finally:
                os.close(source)

    def publish_bytes(self, payload: bytes, media_type: str) -> ArtifactRef:
        self.guard(write=True)
        if len(payload) > self.config.limits.max_worker_output_bytes:
            raise FinlabError("size_limit", "Artifact exceeds byte limit.", exit_code=5)
        with child_directory(self._root_fd, ("staging",)) as parent:
            name = f"bytes-{uuid.uuid4().hex}"
            fd = os.open(name, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent)
            try:
                write_all(fd, payload)
                os.lseek(fd, 0, os.SEEK_SET)
                result = self._publish_fd(fd, media_type, len(payload))
            finally:
                os.close(fd)
                os.unlink(name, dir_fd=parent)
                os.fsync(parent)
        return result

    def register_document(self, original: ArtifactRef, source: SourceConfig, relative_path: str,
                          permission: PermissionRecord, new_acquisition: bool = False) -> str:
        if self.verify_object(original.sha256) != original:
            raise FinlabError("integrity_failure", "Original reference metadata differs.")
        path = PurePosixPath(relative_path)
        if path.is_absolute() or ".." in path.parts or "\\" in relative_path or not path.parts:
            raise FinlabError("invalid_source_path", "Source paths must be relative without traversal.", exit_code=2)
        normalized = path.as_posix()
        if permission.origin != source.kind:
            raise FinlabError("permission_mismatch", "Permission origin differs from the source.", exit_code=6)
        if self.config.runtime.profile == "fictional_development" and source.kind not in {"fictional", "synthetic"}:
            raise FinlabError("unsafe_source_profile", "Fictional development accepts fictional sources only.", exit_code=6)
        event = uuid.uuid4().hex if new_acquisition else None
        observation_id = identity([source.source_id, normalized, original.sha256] + ([event] if event else []))
        with self._transaction() as db:
            row = db.execute("SELECT document_id FROM documents WHERE original_sha256=?", (original.sha256,)).fetchone()
            document_id = row[0] if row else uuid.uuid4().hex
            if row is None:
                db.execute("INSERT INTO documents VALUES (?,?)", (document_id, original.sha256))
            existing = db.execute("SELECT body FROM observations WHERE observation_id=?", (observation_id,)).fetchone()
            if existing is not None:
                old = _parse(SourceObservation, existing[0])
                if old.permission != permission:
                    raise FinlabError("permission_revision_required", "Changed permissions require an explicit new acquisition revision.", exit_code=6)
                return document_id
            previous_permission = db.execute("SELECT body FROM permissions WHERE permission_id=?",
                                             (permission.permission_id,)).fetchone()
            if previous_permission is not None and _parse(PermissionRecord, previous_permission[0]) != permission:
                raise FinlabError("permission_conflict", "A catalog permission ID already has different immutable metadata.", exit_code=6)
            all_rows = db.execute("SELECT body FROM observations WHERE document_id=?", (document_id,)).fetchall()
            observations = [_parse(SourceObservation, row[0]) for row in all_rows]
            for obs in observations:
                if obs.permission.permission_id == permission.permission_id and obs.permission != permission:
                    raise FinlabError("permission_conflict", "An immutable permission ID already differs.", exit_code=6)
            if permission.supersedes is not None:
                prior = [obs for obs in observations if obs.permission.permission_id == permission.supersedes
                         and obs.source_id == source.source_id and obs.relative_path == normalized]
                if (not new_acquisition or not permission.evidence or not prior
                    or any(obs.permission.origin != permission.origin for obs in prior)):
                    raise FinlabError("invalid_permission_revision", "Superseding permissions need matching provenance and evidence.", exit_code=6)
            observation = SourceObservation(observation_id=observation_id, document_id=document_id,
                source_id=source.source_id, relative_path=normalized, original_sha256=original.sha256,
                acquired_at=utc_now(), permission=permission, acquisition_event=event)
            db.execute("INSERT OR IGNORE INTO permissions VALUES (?,?)", (permission.permission_id, _body(permission)))
            db.execute("INSERT INTO observations VALUES (?,?,?,?)",
                       (observation_id, document_id, permission.permission_id, _body(observation)))
        return document_id

    def document(self, document_id: str) -> dict:
        self.guard()
        row = self._db.execute("SELECT * FROM documents WHERE document_id=?", (document_id,)).fetchone()
        if row is None:
            raise FinlabError("unknown_document", "Document is not in this catalog.", exit_code=2)
        return dict(row)

    def documents(self) -> list[dict]:
        self.guard()
        return [dict(row) for row in self._db.execute("SELECT * FROM documents ORDER BY document_id")]

    def observations(self, document_id: str) -> list[SourceObservation]:
        self.document(document_id)
        rows = self._db.execute("SELECT body FROM observations WHERE document_id=? ORDER BY observation_id", (document_id,))
        return [_parse(SourceObservation, row[0]) for row in rows]

    def effective_permission(self, document_id: str, action: str) -> PermissionState:
        if action not in {"access", "training", "redistribution"}:
            raise FinlabError("invalid_permission_action", "Permission action is invalid.", exit_code=2)
        observations = self.observations(document_id)
        superseded = {(obs.source_id, obs.relative_path, obs.permission.supersedes)
                      for obs in observations if obs.permission.supersedes is not None}
        states = [getattr(obs.permission, action) for obs in observations
                  if (obs.source_id, obs.relative_path, obs.permission.permission_id) not in superseded]
        if "denied" in states:
            return "denied"
        if not states or "unknown" in states:
            return "unknown"
        return "permitted"

    def save_stage(self, document_id: str, result: StageResult) -> None:
        self.document(document_id)
        for ref in result.artifacts.values():
            if self.verify_object(ref.sha256) != ref:
                raise FinlabError("integrity_failure", "Stage artifact reference differs.")
        stored = result.model_copy(update={"cached": False})
        with self._transaction() as db:
            row = db.execute("SELECT document_id,body FROM stages WHERE stage_key=?", (result.stage_key,)).fetchone()
            if row is not None:
                old = _parse(StageResult, row[1])
                if row[0] != document_id:
                    raise FinlabError("stage_conflict", "Stage identity belongs to another document.")
                if old.status in {"succeeded", "partial"}:
                    if old != stored:
                        raise FinlabError("stage_conflict", "A completed stage is immutable.")
                    return
            db.execute("INSERT INTO stages VALUES (?,?,?) ON CONFLICT(stage_key) DO UPDATE SET body=excluded.body",
                       (result.stage_key, document_id, _body(stored)))

    def find_stage(self, stage_key: str) -> StageResult | None:
        self.guard()
        row = self._db.execute("SELECT body FROM stages WHERE stage_key=?", (stage_key,)).fetchone()
        if row is None:
            return None
        result = _parse(StageResult, row[0])
        for ref in result.artifacts.values():
            if self.verify_object(ref.sha256) != ref:
                raise FinlabError("integrity_failure", "Cached artifact metadata differs.")
        return result.model_copy(update={"cached": result.status in {"succeeded", "partial"}})

    def stages(self, document_id: str) -> list[StageResult]:
        self.document(document_id)
        return [_parse(StageResult, row[0]) for row in self._db.execute(
            "SELECT body FROM stages WHERE document_id=? ORDER BY stage_key", (document_id,))]

    def put_named(self, namespace: str, name: str, artifact: ArtifactRef) -> None:
        component(namespace)
        component(name)
        if self.verify_object(artifact.sha256) != artifact:
            raise FinlabError("integrity_failure", "Named object reference differs.")
        with self._transaction() as db:
            row = db.execute("SELECT sha256 FROM named WHERE namespace=? AND name=?", (namespace, name)).fetchone()
            if row is not None and row[0] != artifact.sha256:
                raise FinlabError("immutable_conflict", "Named reference already points to different bytes.")
            db.execute("INSERT OR IGNORE INTO named VALUES (?,?,?)", (namespace, name, artifact.sha256))

    def get_named(self, namespace: str, name: str) -> ArtifactRef | None:
        component(namespace)
        component(name)
        self.guard()
        row = self._db.execute("SELECT sha256 FROM named WHERE namespace=? AND name=?", (namespace, name)).fetchone()
        return None if row is None else self.verify_object(row[0])

    def list_named(self, namespace: str) -> list[tuple[str, ArtifactRef]]:
        component(namespace)
        self.guard()
        return [(row[0], self.verify_object(row[1])) for row in self._db.execute(
            "SELECT name,sha256 FROM named WHERE namespace=? ORDER BY name", (namespace,))]

    def export_bundle(self, parts: tuple[str, ...], files: dict[str, bytes]) -> Path:
        self.guard(write=True)
        if not parts or parts[0] not in {"drafts", "reviewed", "fixtures", "releases"}:
            raise FinlabError("invalid_export", "An explicit export namespace is required.", exit_code=2)
        for part in parts:
            component(part)
        if len(parts) > 8 or not files or len(files) > 100 or "bundle.json" in files:
            raise FinlabError("invalid_export", "Bundle layout exceeds limits or uses a reserved name.", exit_code=2)
        total = sum(len(payload) for payload in files.values())
        if total > self.config.limits.max_worker_output_bytes:
            raise FinlabError("size_limit", "Bundle exceeds byte limit.", exit_code=5)
        references = {component(name): self.publish_bytes(payload, "application/octet-stream") for name, payload in files.items()}
        manifest = canonical_json({"bundle_version": "1", "parts": parts,
                                   "files": {name: ref.model_dump(mode="json") for name, ref in references.items()}})
        ref = self.publish_bytes(manifest, "application/json")
        with child_directory(self._root_fd, ("exports",) + parts, create=True) as target:
            try:
                previous = os.open("bundle.json", FILE_FLAGS, dir_fd=target)
            except FileNotFoundError:
                pass
            else:
                try:
                    if read_fd(previous, self.config.limits.max_worker_output_bytes) != manifest:
                        raise FinlabError("immutable_conflict", "An existing completed bundle differs.")
                finally:
                    os.close(previous)
            if set(os.listdir(target)) - set(files) - {"bundle.json"}:
                raise FinlabError("immutable_conflict", "Bundle contains undeclared files.")
            for name, artifact in references.items():
                with child_directory(self._root_fd, ("objects", "sha256", artifact.sha256[:2])) as objects:
                    try:
                        os.link(artifact.sha256, name, src_dir_fd=objects, dst_dir_fd=target, follow_symlinks=False)
                    except FileExistsError:
                        fd = os.open(name, FILE_FLAGS, dir_fd=target)
                        try:
                            actual, size = hash_fd(fd, artifact.size_bytes)
                            if actual != artifact.sha256 or size != artifact.size_bytes:
                                raise FinlabError("immutable_conflict", "An existing export file differs.")
                        finally:
                            os.close(fd)
            _immutable_metadata(target, "bundle.json", manifest)
            os.fsync(target)
        with self._transaction() as db:
            key = identity(parts)
            row = db.execute("SELECT manifest_sha256 FROM bundles WHERE bundle_key=?", (key,)).fetchone()
            if row is not None and row[0] != ref.sha256:
                raise FinlabError("immutable_conflict", "An existing bundle manifest differs.")
            db.execute("INSERT OR IGNORE INTO bundles VALUES (?,?)", (key, ref.sha256))
        return self.config.storage.root.joinpath("exports", *parts)

    def start_attempt(self, task: str) -> tuple[str, str, Path]:
        self.guard(write=True)
        from finlab.platforms.runtime import INPUTS, OUTPUTS
        if task not in OUTPUTS or task not in INPUTS:
            raise FinlabError("invalid_task", "Worker task is not allowlisted.", exit_code=2)
        self.require_worker_capacity()
        if self._db.execute("SELECT 1 FROM attempts WHERE status IN ('prepared','running') LIMIT 1").fetchone():
            raise FinlabError("recovery_required", "An unfinished attempt requires recovery before launching.")
        attempt_id = uuid.uuid4().hex
        unit = f"finlab-{attempt_id}.service"
        with child_directory(self._root_fd, ("staging", attempt_id), create=True):
            pass
        with self._transaction() as db:
            db.execute("INSERT INTO attempts VALUES (?,?,?,'prepared',?,NULL,NULL)", (attempt_id, unit, task, utc_now()))
        return attempt_id, unit, self.config.storage.root / "staging" / attempt_id

    def activate_attempt(self, attempt_id: str) -> None:
        with self._transaction() as db:
            if db.execute("UPDATE attempts SET status='running' WHERE attempt_id=? AND status='prepared'",
                          (attempt_id,)).rowcount != 1:
                raise FinlabError("attempt_conflict", "Only a prepared attempt can be launched.")

    def finish_attempt(self, attempt_id: str, status: str, reason: str | None = None) -> None:
        component(attempt_id)
        if status not in {"succeeded", "failed", "interrupted", "blocked"}:
            raise FinlabError("invalid_attempt_state", "Attempt status is invalid.")
        if reason is not None:
            component(reason)
        with self._transaction() as db:
            if db.execute("UPDATE attempts SET status=?,finished_at=?,reason=? WHERE attempt_id=? AND status IN ('prepared','running')",
                          (status, utc_now(), reason, attempt_id)).rowcount != 1:
                raise FinlabError("attempt_conflict", "Attempt is absent or already finished.")

    def attempts(self) -> list[dict]:
        self.guard()
        return [dict(row) for row in self._db.execute("SELECT * FROM attempts ORDER BY started_at")]

    def verify(self) -> dict:
        self.guard()
        if [row[0] for row in self._db.execute("PRAGMA quick_check")] != ["ok"]:
            raise FinlabError("integrity_failure", "Manifest consistency check failed.")
        if self._db.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise FinlabError("integrity_failure", "Manifest contains broken references.")
        _verify_catalog(self._db)
        count = 0
        for row in self._db.execute("SELECT sha256 FROM objects ORDER BY sha256"):
            self.verify_object(row[0])
            count += 1
        return {"dataset_id": self._marker["dataset_id"], "objects_verified": count,
                "unfinished_attempts": sum(row["status"] in {"prepared", "running"} for row in self.attempts())}

    def recover(self, *, abandon_unavailable: list[str] | None = None) -> dict:
        self.guard(write=True)
        from finlab.platforms.runtime import release_unit, terminate_unit, unit_unavailable
        attempts = self.attempts()
        requested = abandon_unavailable or []
        if len(requested) > 100 or len(set(requested)) != len(requested):
            raise FinlabError("invalid_recovery_request", "Recovery IDs must be unique and bounded.", exit_code=2)
        selected = set(requested)
        recorded = {attempt["attempt_id"]: attempt for attempt in attempts}
        for attempt_id in selected:
            component(attempt_id)
            attempt = recorded.get(attempt_id)
            if attempt is None or attempt["status"] != "running":
                raise FinlabError("invalid_recovery_request", "An assertion must select an exact running attempt.", exit_code=2)
            if not unit_unavailable(attempt["unit"]):
                raise FinlabError("abandon_refused", "Operator abandonment requires explicit unavailable unit metadata.")
        recovered = []
        terminated = []
        asserted = []
        for attempt in attempts:
            if attempt["status"] == "running":
                if attempt["attempt_id"] in selected:
                    if not unit_unavailable(attempt["unit"]):
                        raise FinlabError("abandon_refused", "Recorded unit availability changed before the assertion.")
                    self.finish_attempt(attempt["attempt_id"], "interrupted", "operator_asserted_unit_quiescent")
                    recovered.append(attempt["attempt_id"])
                    asserted.append(attempt["attempt_id"])
                    continue  # Never stop, kill or reset a unit whose identity/state is unavailable.
                terminate_unit(attempt["unit"])
                self.finish_attempt(attempt["attempt_id"], "interrupted", "coordinator_interrupted")
                recovered.append(attempt["attempt_id"])
                terminated.append(attempt["unit"])
            elif attempt["status"] == "prepared":
                self.finish_attempt(attempt["attempt_id"], "interrupted", "prelaunch_interrupted")
                recovered.append(attempt["attempt_id"])
        report = self.verify()
        for unit in terminated:
            try:
                release_unit(unit)
            except FinlabError:
                pass
        return {**report, "interrupted_attempts": recovered, "staging_preserved": True,
                "operator_asserted_quiescent": asserted, "assertions_verify_death": False}

    def backup(self, target: Path) -> dict:
        from finlab.platforms.backup import create_backup
        return create_backup(self, target)

    def restore(self, backup: Path) -> dict:
        from finlab.platforms.backup import restore_backup
        return restore_backup(self, backup)
