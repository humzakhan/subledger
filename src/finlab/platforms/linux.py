"""Read-only mount inspection and ext4/direct-mount operator guards."""

from __future__ import annotations

import os
import re
import stat
import sys
from dataclasses import dataclass
from pathlib import Path

from finlab.config import AppConfig
from finlab.errors import FinlabError, StorageUnavailable
from finlab.platforms.filesystem import directory, read_json_path


def _decode(value: str) -> str:
    return re.sub(r"\\([0-7]{3})", lambda match: chr(int(match[1], 8)), value)


@dataclass(frozen=True)
class Mount:
    mount_id: str
    device: str
    filesystem_root: str
    path: Path
    filesystem: str
    readonly: bool


def mounts() -> list[Mount]:
    if sys.platform != "linux":
        raise FinlabError("unsupported_platform", "Only the Linux reference store is implemented.")
    try:
        with Path("/proc/self/mountinfo").open("rb") as stream:
            payload = stream.read(4_194_305)
        if len(payload) > 4_194_304:
            raise FinlabError("unsupported_mount", "Mount metadata exceeds the inspection limit.")
        result = []
        for line in payload.decode("utf-8").splitlines():
            left, right = line.split(" - ", 1)
            fields, tail = left.split(), right.split()
            result.append(Mount(fields[0], fields[2], _decode(fields[3]),
                                Path(_decode(fields[4])), tail[0], "ro" in fields[5].split(",")))
        return result
    except (OSError, ValueError, IndexError, UnicodeError) as exc:
        raise StorageUnavailable("Cannot inspect Linux mount identity.") from exc


def _volume_id(mount: Mount, *, required: bool) -> str | None:
    matches = []
    try:
        with os.scandir("/dev/disk/by-uuid") as entries:
            for entry in entries:
                try:
                    info = entry.stat(follow_symlinks=True)
                except FileNotFoundError:
                    continue
                if stat.S_ISBLK(info.st_mode):
                    device = f"{os.major(info.st_rdev)}:{os.minor(info.st_rdev)}"
                    if device == mount.device:
                        matches.append(entry.name)
    except OSError as exc:
        if required:
            raise FinlabError("volume_identity_unavailable", "Filesystem UUID cannot be resolved.") from exc
    if len(matches) != 1:
        if required:
            raise FinlabError("volume_identity_unavailable", "Filesystem UUID is absent or ambiguous.")
        return None
    return f"fsuuid:{matches[0]}"


class VolumeGuard:
    """Mount/device snapshots are rechecked; operator claims are not OS proofs."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.initial: Mount | None = None

    def inspect(self, *, write: bool = False, expected: str | None = None) -> dict:
        storage = self.config.storage
        root = storage.root.absolute()
        entries = mounts()
        external = storage.mode == "external_volume"
        if not external and self.config.runtime.profile != "fictional_development":
            raise FinlabError("unsafe_storage_profile", "Directory stores are fictional development only.")
        if external:
            if storage.mount_root is None or not root.is_relative_to(storage.mount_root.absolute()):
                raise FinlabError("invalid_mount_root", "External data root must be below its mount root.")
            if root == storage.mount_root.absolute():
                raise FinlabError("invalid_mount_root", "External dataset needs a child directory.")
            selected = [item for item in entries if item.path == storage.mount_root.absolute()]
        else:
            containing = [item for item in entries if root.is_relative_to(item.path)]
            deepest = max((len(item.path.parts) for item in containing), default=0)
            selected = [item for item in containing if len(item.path.parts) == deepest]
        if not selected:
            raise StorageUnavailable()
        if len(selected) != 1:
            raise FinlabError("unsupported_mount", "Mount identity is ambiguous.")
        mount = selected[0]
        if any(item.path != mount.path and (
            item.path.is_relative_to(root) or (
                root.is_relative_to(item.path) and item.path.is_relative_to(mount.path)
            )) for item in entries):
            raise FinlabError("unsupported_mount", "Nested mounts in the dataset root are forbidden.")
        if mount.filesystem != "ext4" or mount.filesystem_root != "/":
            raise FinlabError("unsupported_filesystem", "Reference storage requires a direct ext4 mount.")
        if len([item for item in entries if item.device == mount.device]) != 1:
            raise FinlabError("unsupported_mount", "Mount aliases for the selected device are forbidden.")
        if write and mount.readonly:
            raise StorageUnavailable("Configured storage is read-only.")
        with directory(mount.path) as fd:
            info = os.fstat(fd)
            if f"{os.major(info.st_dev)}:{os.minor(info.st_dev)}" != mount.device:
                raise FinlabError("volume_mismatch", "Mount and directory devices disagree.")
        volume_id = _volume_id(mount, required=external)
        intended = expected or storage.expected_volume_id
        if external and intended is not None and volume_id != intended:
            raise FinlabError("volume_mismatch", "The mounted filesystem does not match its binding.")
        if self.initial is not None and mount != self.initial:
            raise StorageUnavailable("Storage mount identity changed during this session.")
        self.initial = mount
        return {"mode": storage.mode, "filesystem": mount.filesystem, "volume_id": volume_id,
                "device": mount.device, "mount_id": mount.mount_id, "readonly": mount.readonly}

    def require_operator(self) -> None:
        if self.config.storage.mode != "external_volume":
            return
        path = self.config.storage.operator_record
        if path is None:
            raise FinlabError("operator_setup_required", "A trusted direct-mount operator record is required.")
        record = read_json_path(path)
        valid = (record.get("operator_record_version") == "1"
                 and record.get("direct_mount") is True
                 and record.get("covered_mountpoint_unwritable") is True
                 and type(record.get("runtime_uid")) is int
                 and record["runtime_uid"] == os.getuid()
                 and record.get("volume_id") == self.inspect()["volume_id"])
        if self.config.runtime.profile == "private_local":
            valid = valid and all(record.get(key) is True for key in (
                "encrypted_storage", "separate_runtime_identity", "coding_agents_denied",
                "outbound_network_denied"))
        if not valid:
            raise FinlabError("operator_setup_required", "Operator record does not cover this deployment.")
