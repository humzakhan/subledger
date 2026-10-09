"""Bubblewrap/systemd user cgroup worker launcher; no unconfined fallback.

Readiness is INSPECTION_ONLY. Every actual job waits at a startup gate until its
cgroup limits and namespace identities have been inspected by the coordinator.
No capability tests, receipts, or probe workloads are created here.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from finlab.contracts import ArtifactRef
from finlab.errors import FinlabError
from finlab.platforms.allocation import allocation_policy
from finlab.platforms.filesystem import (
    FILE_FLAGS, child_directory, component, directory, hash_fd, regular, unchanged, write_all,
)
from finlab.platforms.signals import read_control, write_control
from finlab.util import canonical_json, identity

if TYPE_CHECKING:
    from finlab.store import StoreSession

POLICY_VERSION = "bubblewrap-systemd-v2"
UNIT = re.compile(r"finlab-[0-9a-f]{32}\.service\Z")
OUTPUTS = {"intake": {"evidence": "evidence.json"}, "ocr": {"evidence": "evidence.json"},
           "render": {"pdf": "statement.pdf"}, "variant": {"pdf": "statement.pdf"}}
INPUTS = {"intake": {"original": "application/pdf"}, "ocr": {"original": "application/pdf"},
          "render": {"truth": "application/json"}, "variant": {"original": "application/pdf"}}
BWRAP_VERSION = re.compile(rb"bubblewrap ((?:0|[1-9][0-9]{0,5})\.(?:0|[1-9][0-9]{0,5})\.(?:0|[1-9][0-9]{0,5}))\n?\Z")


def _bubblewrap_version() -> str:
    """Read bounded version metadata only; do not launch a sandbox/probe job."""
    process = None
    try:
        process = subprocess.Popen(["/usr/bin/bwrap", "--version"], env=_manager_env(),
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, close_fds=True)
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=2)
            raise FinlabError("runtime_bwrap_version_unavailable", "Bubblewrap version metadata timed out.") from None
        if process.stdout is None:
            raise FinlabError("runtime_bwrap_version_unavailable", "Bubblewrap version metadata pipe is unavailable.")
        # Wait before reading: oversized output fills a finite kernel pipe and
        # times out. Nonblocking raw read bounds memory and avoids waiting on
        # an unexpected inherited pipe writer after the version process exits.
        os.set_blocking(process.stdout.fileno(), False)
        payload = os.read(process.stdout.fileno(), 257)
        match = BWRAP_VERSION.fullmatch(payload) if len(payload) <= 256 else None
        if process.returncode != 0 or match is None:
            raise FinlabError("runtime_bwrap_version_unavailable", "Cannot read strict numeric bubblewrap version metadata.")
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise FinlabError("runtime_bwrap_version_unavailable", "Cannot inspect /usr/bin/bwrap version; provision bubblewrap >=0.7.0.") from exc
    finally:
        if process is not None and process.stdout is not None:
            process.stdout.close()
    version = match[1].decode("ascii")
    if tuple(int(part) for part in version.split(".")) < (0, 7, 0):
        raise FinlabError("runtime_bwrap_version_unsupported", "Bubblewrap >=0.7.0 is required for bounded --size/--tmpfs scratch.")
    return version


def _scratch_bytes(output_limit: int) -> int:
    page = int(os.sysconf("SC_PAGE_SIZE"))
    return ((output_limit + page - 1) // page) * page


def _manager_env() -> dict[str, str]:
    uid = os.getuid()
    return {"PATH": "/usr/bin:/bin", "LANG": "C", "XDG_RUNTIME_DIR": f"/run/user/{uid}",
            "DBUS_SESSION_BUS_ADDRESS": f"unix:path=/run/user/{uid}/bus"}


def _control(arguments: list[str], *, allow_failure: bool = False) -> str:
    """Bounded metadata only; never pipe worker output or exception text to journals."""
    try:
        result = subprocess.run(["/usr/bin/systemctl", "--user", *arguments],
            env=_manager_env(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, timeout=6, check=False, close_fds=True)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise FinlabError("runtime_manager_unavailable", "Cannot inspect the systemd user manager.") from exc
    if len(result.stdout) > 65_536:
        raise FinlabError("runtime_metadata_limit", "Runtime manager metadata exceeded its bound.")
    if result.returncode != 0 and not allow_failure:
        raise FinlabError("runtime_manager_unavailable", "Systemd user manager operation failed.")
    return result.stdout.decode("utf-8", errors="strict")


def _properties(unit: str, names: tuple[str, ...]) -> dict[str, str]:
    payload = _control(["show", unit, "--no-pager", *[f"--property={name}" for name in names]])
    result = dict(line.split("=", 1) for line in payload.splitlines() if "=" in line)
    if any(name not in result for name in names):
        raise FinlabError("runtime_manager_unavailable", "Unit metadata is incomplete.")
    return result


def _cgroup(relative: str) -> Path:
    path = PurePosixPath(relative)
    if not path.is_absolute() or ".." in path.parts or relative == "/":
        raise FinlabError("runtime_cgroup_unavailable", "A distinct worker cgroup is required.")
    return Path("/sys/fs/cgroup").joinpath(*path.parts[1:])


def _text(path: Path) -> str:
    try:
        with path.open("rb") as stream:
            payload = stream.read(65_537)
        if len(payload) > 65_536:
            raise FinlabError("runtime_metadata_limit", "Cgroup metadata exceeds its bound.")
        return payload.decode("ascii").strip()
    except (OSError, UnicodeError) as exc:
        raise FinlabError("runtime_cgroup_unavailable", "Cannot inspect required cgroup metadata.") from exc


def _setup(session: StoreSession) -> dict:
    ref = session.get_named("runtime_setup", "linux-v1")
    if ref is None:
        raise FinlabError("runtime_setup_required", "Provision and register an opaque offline runtime bundle first.")
    return _validate_setup(session, session.read_json(ref.sha256))


def _validate_setup(session: StoreSession, value: dict) -> dict:
    try:
        return _validated_setup(session, value)
    except OSError as exc:
        raise FinlabError("unsafe_runtime_bind", "Runtime setup requires accessible, link-free copied bundle paths.") from exc


def _validated_setup(session: StoreSession, value: dict) -> dict:
    required = {"setup_version", "runtime_root", "interpreter", "library_binds"}
    if set(value) != required or value.get("setup_version") != "1":
        raise FinlabError("invalid_runtime_setup", "Runtime setup schema is invalid.", exit_code=2)
    if not isinstance(value["runtime_root"], str) or not isinstance(value["interpreter"], str):
        raise FinlabError("invalid_runtime_setup", "Runtime paths must be strings.", exit_code=2)
    root = Path(value["runtime_root"])
    if not root.is_absolute() or any(part in {".", ".."} for part in root.parts):
        raise FinlabError("invalid_runtime_setup", "Runtime bundle needs an absolute opaque path.")
    for part in root.parts[1:]:
        component(part)
    store = session.config.storage.root.absolute()
    home = Path.home().absolute()
    if (len(root.parts) < 3 or root.parts[1] not in {"opt", "srv"}
            or root.is_relative_to(home) or home.is_relative_to(root)):
        raise FinlabError("unsafe_runtime_bind", "Runtime bundle must be an opaque provisioned /opt or /srv child outside homes.")
    if root.is_relative_to(store) or store.is_relative_to(root):
        raise FinlabError("unsafe_runtime_bind", "Runtime bundle and sensitive store must be disjoint.")
    for source in session.config.sources:
        source_path = source.path.absolute()
        if root.is_relative_to(source_path) or source_path.is_relative_to(root):
            raise FinlabError("unsafe_runtime_bind", "Runtime bundle and configured source data must be disjoint.")
    interpreter = PurePosixPath(value["interpreter"])
    if not interpreter.is_relative_to(PurePosixPath("/runtime")) or ".." in interpreter.parts:
        raise FinlabError("invalid_runtime_setup", "Interpreter must be inside the runtime bundle.")
    with directory(root) as fd:
        info = os.fstat(fd)
        if info.st_uid not in {0, os.getuid()} or info.st_mode & 0o022:
            raise FinlabError("unsafe_runtime_bind", "Runtime root must not be writable by another identity.")
    binary = root.joinpath(*interpreter.relative_to("/runtime").parts)
    with directory(binary.parent) as fd:
        executable = os.open(binary.name, FILE_FLAGS, dir_fd=fd)
        try:
            info = regular(executable)
            if not info.st_mode & 0o111:
                raise FinlabError("invalid_runtime_setup", "Runtime interpreter must be an executable regular file.")
        finally:
            os.close(executable)
    binds = value["library_binds"]
    if not isinstance(binds, list) or len(binds) > 16:
        raise FinlabError("invalid_runtime_setup", "Runtime library bind list exceeds its bound.")
    allowed = {"/lib", "/lib64", "/usr/lib", "/usr/lib64", "/usr/share/fonts", "/etc/fonts",
               "/usr/share/fontconfig", "/lib/x86_64-linux-gnu", "/usr/lib/x86_64-linux-gnu",
               "/lib/aarch64-linux-gnu", "/usr/lib/aarch64-linux-gnu"}
    destinations = set()
    for bind in binds:
        if (not isinstance(bind, dict) or set(bind) != {"source", "target"}
                or not isinstance(bind["target"], str) or not isinstance(bind["source"], str)
                or bind["target"] not in allowed or bind["target"] in destinations):
            raise FinlabError("unsafe_runtime_bind", "Runtime library target is not allowlisted.")
        destinations.add(bind["target"])
        source = Path(bind["source"])
        if not source.is_absolute() or source.is_relative_to(store) or store.is_relative_to(source):
            raise FinlabError("unsafe_runtime_bind", "Library bind must be disjoint from the store.")
        if not source.is_relative_to(root):
            raise FinlabError("unsafe_runtime_bind", "Native/font sources must be copied inside the prefetched runtime bundle.")
        for part in source.parts[1:]:
            component(part)
        with directory(source):
            pass
    return value


def configure_runtime(session: StoreSession, setup: dict) -> ArtifactRef:
    """Register a reviewed operator layout; this does not verify isolation."""
    value = _validate_setup(session, setup)
    ref = session.publish_bytes(canonical_json(value), "application/json")
    session.put_named("runtime_setup", "linux-v1", ref)
    return ref


def runtime_identity(session: StoreSession) -> str:
    """Bounded streamed inventory of actual runtime, native libraries, and assets."""
    import hashlib
    import stat
    from finlab.platforms.filesystem import unchanged
    setup = _setup(session)
    paths = sorted({setup["runtime_root"], *[bind["source"] for bind in setup["library_binds"]]})
    roots = [path for path in paths if not any(path != other and Path(path).is_relative_to(Path(other)) for other in paths)]
    anchors = {}
    for path in roots:
        with directory(Path(path)) as fd:
            info = os.fstat(fd)
            anchors[path] = [info.st_dev, info.st_ino, info.st_mtime_ns, info.st_ctime_ns]
    cache = session._runtime_inventory
    if cache is not None:
        if cache["setup"] != setup or cache["anchors"] != anchors:
            raise FinlabError("runtime_changed", "Runtime roots changed during the writer session.")
        return cache["fingerprint"]
    records = []
    total = 0
    count = 0
    for root_name in roots:
        root = Path(root_name)
        stack = [(root, ())]
        while stack:
            path, parts = stack.pop()
            if len(parts) > 32:
                raise FinlabError("runtime_inventory_limit", "Runtime inventory exceeds its depth bound.")
            with directory(path) as fd:
                with os.scandir(fd) as entries:
                    names = []
                    for entry in entries:
                        count += 1
                        if count > 100_000:
                            raise FinlabError("runtime_inventory_limit", "Runtime inventory exceeds its file bound.")
                        names.append(entry.name)
                    names.sort()
                for name in names:
                    info = os.stat(name, dir_fd=fd, follow_symlinks=False)
                    relative = "/".join(parts + (name,))
                    if stat.S_ISLNK(info.st_mode):
                        raise FinlabError("unsafe_runtime_bind", "Materialize runtime/native/font symlinks during bundle preparation.")
                    elif stat.S_ISDIR(info.st_mode):
                        stack.append((path / name, parts + (name,)))
                    elif stat.S_ISREG(info.st_mode):
                        source = os.open(name, FILE_FLAGS, dir_fd=fd)
                        try:
                            before = regular(source)
                            h = hashlib.sha256()
                            while chunk := os.read(source, 1_048_576):
                                total += len(chunk)
                                if total > 8_589_934_592:
                                    raise FinlabError("runtime_inventory_limit", "Runtime inventory exceeds its byte bound.")
                                h.update(chunk)
                            unchanged(before, os.fstat(source))
                            unchanged(before, os.stat(name, dir_fd=fd, follow_symlinks=False))
                        finally:
                            os.close(source)
                        records.append([root_name, relative, "file", h.hexdigest(), info.st_mode & 0o777])
                    else:
                        raise FinlabError("unsafe_runtime_bind", "Runtime source contains a special file.")
    fingerprint = identity({"setup": setup, "inventory": sorted(records)})
    session._runtime_inventory = {"setup": setup, "anchors": anchors, "fingerprint": fingerprint}
    return fingerprint


def readiness(session: StoreSession) -> dict:
    session.guard()
    setup = _setup(session)
    for name in ("bwrap", "systemd-run", "systemctl"):
        resolved = shutil.which(name, path="/usr/bin:/bin")
        if resolved is None:
            if name == "bwrap":
                raise FinlabError("runtime_bwrap_version_unavailable", "Provision bubblewrap >=0.7.0 at /usr/bin/bwrap.")
            raise FinlabError("runtime_tool_missing", "A required confinement tool is not installed.")
    tool_hashes = {}
    bwrap_version = ""
    with directory(Path("/usr/bin")) as bin_fd:
        for name in ("bwrap", "systemd-run", "systemctl"):
            try:
                fd = os.open(name, FILE_FLAGS, dir_fd=bin_fd)
            except OSError as exc:
                if name == "bwrap":
                    raise FinlabError("runtime_bwrap_version_unavailable", "Cannot read the required /usr/bin/bwrap tool.") from exc
                raise
            try:
                info = regular(fd)
                anchor = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
                cached = session._runtime_tools.get(name)
                if cached is not None:
                    if cached[0] != anchor:
                        raise FinlabError("runtime_changed", "Confinement tools changed during the session.")
                    tool_hashes[name] = cached[1]
                else:
                    digest, _ = hash_fd(fd, 16_777_216)
                    session._runtime_tools[name] = (anchor, digest)
                    tool_hashes[name] = digest
                if name == "bwrap":
                    cached_version = session._runtime_tools.get("bwrap-version")
                    if cached_version is not None:
                        if cached_version[0] != anchor:
                            raise FinlabError("runtime_changed", "Bubblewrap changed during the session.")
                        bwrap_version = cached_version[1]
                    else:
                        bwrap_version = _bubblewrap_version()
                        unchanged(info, os.fstat(fd))
                        unchanged(info, os.stat(name, dir_fd=bin_fd, follow_symlinks=False))
                        session._runtime_tools["bwrap-version"] = (anchor, bwrap_version)
            except OSError as exc:
                if name == "bwrap":
                    raise FinlabError("runtime_bwrap_version_unavailable", "Cannot read the required /usr/bin/bwrap tool metadata.") from exc
                raise
            finally:
                os.close(fd)
    namespace_limit = _text(Path("/proc/sys/user/max_user_namespaces"))
    if not namespace_limit.isdecimal() or int(namespace_limit) == 0:
        raise FinlabError("runtime_namespace_unavailable", "Unprivileged user namespaces are unavailable.")
    clone_policy = Path("/proc/sys/kernel/unprivileged_userns_clone")
    if clone_policy.exists() and _text(clone_policy) != "1":
        raise FinlabError("runtime_namespace_unavailable", "Kernel policy disables unprivileged user namespaces.")
    if not Path("/sys/fs/cgroup/cgroup.controllers").is_file():
        raise FinlabError("runtime_cgroup_unavailable", "Cgroup v2 is required.")
    properties = _properties("init.scope", ("ControlGroup",))
    manager = _cgroup(properties["ControlGroup"]).parent
    controllers = set(_text(manager / "cgroup.controllers").split())
    if not {"memory", "cpu", "pids"} <= controllers:
        raise FinlabError("runtime_controller_missing", "User manager lacks delegated memory/cpu/pids controllers.")
    policy = {"policy_version": POLICY_VERSION, "setup": setup, "runtime_identity": runtime_identity(session),
              "tool_hashes": tool_hashes, "bubblewrap_version": bwrap_version,
              "allocation_policy": allocation_policy(),
              "limits": session.config.limits.model_dump(mode="json"),
              "kernel": os.uname().release, "uid": os.getuid(),
              "user_namespace_limit": namespace_limit,
              "manager_cgroup": properties["ControlGroup"]}
    return {"status": "INSPECTION_ONLY", "configured": True, "verified": False,
            "policy_fingerprint": identity(policy), "controllers": sorted(controllers),
            "runtime_identity": policy["runtime_identity"],
            "bubblewrap_version": bwrap_version,
            "job_inspection_required": True}


def verify_runtime(session: StoreSession, *, fictional: bool = True) -> dict:
    """User-invoked readiness inspection, despite the historical command name."""
    if not fictional:
        raise FinlabError("invalid_runtime_mode", "This entry point performs inspection only.", exit_code=2)
    return readiness(session)


def _unit_cgroup(unit: str) -> tuple[dict[str, str], Path | None]:
    if not UNIT.fullmatch(unit):
        raise FinlabError("invalid_unit", "Only a recorded opaque finlab unit may be targeted.")
    try:
        properties = _properties(unit, ("LoadState", "ActiveState", "SubState", "ControlGroup"))
    except FinlabError as exc:
        raise FinlabError("recovery_blocked", "Recorded unit state cannot be inspected safely.") from exc
    if properties["LoadState"] == "not-found":
        # A vanished unit does not prove that all descendants were terminated.
        raise FinlabError("recovery_blocked", "Recorded unit state is unavailable; termination cannot be established.")
    relative = properties["ControlGroup"]
    return properties, _cgroup(relative) if relative else None


def unit_unavailable(unit: str) -> bool:
    """Only an explicit not-found result permits an operator quiescence assertion."""
    if not UNIT.fullmatch(unit):
        raise FinlabError("invalid_unit", "Only a recorded opaque finlab unit may be inspected.")
    payload = _control(["show", unit, "--no-pager", "--property=LoadState"], allow_failure=True)
    lines = payload.splitlines()
    if len(lines) != 1 or not lines[0].startswith("LoadState="):
        raise FinlabError("recovery_blocked", "Recorded unit availability cannot be inspected.")
    state = lines[0].split("=", 1)[1]
    if state not in {"not-found", "loaded", "stub", "error", "merged", "masked", "bad-setting"}:
        raise FinlabError("recovery_blocked", "Recorded unit load state is unavailable.")
    return state == "not-found"


def _dead(unit: str, *, recorded_cgroup: Path | None = None) -> bool:
    properties, current = _unit_cgroup(unit)
    if properties["ActiveState"] not in {"inactive", "failed"}:
        return False
    cgroup = current or recorded_cgroup
    if cgroup is not None:
        try:
            cgroup.stat()
        except FileNotFoundError:
            return True
        except OSError as exc:
            raise FinlabError("recovery_blocked", "Recorded cgroup availability cannot be established.") from exc
        try:
            events = dict(line.split() for line in _text(cgroup / "cgroup.events").splitlines())
            return events.get("populated") == "0" and not _text(cgroup / "cgroup.procs")
        except FinlabError as exc:
            raise FinlabError("recovery_blocked", "Recorded cgroup termination cannot be inspected.") from exc
    return True


def terminate_unit(unit: str, *, recorded_cgroup: Path | None = None) -> None:
    if _dead(unit, recorded_cgroup=recorded_cgroup):
        return
    # A clean stop can garbage-collect transient state before inspection. Force
    # failure of the owned cgroup so CollectMode=inactive retains its death state.
    _control(["kill", "--kill-whom=all", "--signal=KILL", unit])
    end = time.monotonic() + 5
    while time.monotonic() < end:
        if _dead(unit, recorded_cgroup=recorded_cgroup):
            return
        time.sleep(0.1)
    raise FinlabError("recovery_blocked", "Worker cgroup termination could not be established.")


def release_unit(unit: str) -> None:
    """Caller must first durably finish the corresponding owned attempt."""
    if not _dead(unit):
        raise FinlabError("recovery_blocked", "Active unit metadata cannot be released.")
    _control(["reset-failed", unit])


def _duration_us(value: str) -> int:
    factors = {"us": 1, "ms": 1000, "s": 1_000_000, "min": 60_000_000,
               "h": 3_600_000_000, "d": 86_400_000_000}
    total = 0
    for item in value.split():
        match = re.fullmatch(r"([0-9]+)(us|ms|s|min|h|d)", item)
        if match is None:
            raise FinlabError("runtime_confinement_failure", "Cannot interpret the actual service time limit.")
        total += int(match[1]) * factors[match[2]]
    return total


def _inspect_job(unit: str, ready: dict, limits: object, setup: dict, task: str, job_path: Path) -> Path:
    from finlab.config import Limits
    if not isinstance(limits, Limits):
        raise FinlabError("invalid_limits", "Worker limits have an invalid contract.")
    properties = _properties(unit, ("ControlGroup", "ActiveState", "KillMode", "RuntimeMaxUSec",
                                    "LimitNOFILE", "LimitCORE", "LimitCPU", "LimitFSIZE",
                                    "TimeoutStopUSec", "MemoryMax", "MemorySwapMax", "TasksMax", "CollectMode"))
    if (properties["ActiveState"] != "active" or properties["KillMode"] != "control-group"
            or properties["CollectMode"] != "inactive"):
        raise FinlabError("runtime_confinement_failure", "Transient service policy differs from the required policy.")
    expected = {"LimitNOFILE": limits.max_worker_open_files, "LimitCORE": 0,
                "LimitCPU": limits.max_worker_seconds, "LimitFSIZE": limits.max_worker_output_bytes,
                "MemoryMax": limits.max_worker_memory_bytes, "MemorySwapMax": 0,
                "TasksMax": limits.max_worker_tasks}
    if any(properties[key] != str(value) for key, value in expected.items()):
        raise FinlabError("runtime_confinement_failure", "Actual service hard limits differ from configuration.")
    if (_duration_us(properties["RuntimeMaxUSec"]) != limits.max_worker_seconds * 1_000_000
            or _duration_us(properties["TimeoutStopUSec"]) > 5_000_000):
        raise FinlabError("runtime_confinement_failure", "Actual service time limits differ from configuration.")
    cgroup = _cgroup(properties["ControlGroup"])
    expected_files = {"memory.max": limits.max_worker_memory_bytes, "memory.swap.max": 0,
                      "pids.max": limits.max_worker_tasks}
    if any(_text(cgroup / name) != str(value) for name, value in expected_files.items()):
        raise FinlabError("runtime_confinement_failure", "Actual cgroup hard limits differ from configuration.")
    quota, period = _text(cgroup / "cpu.max").split()
    if quota == "max" or int(quota) > int(period):
        raise FinlabError("runtime_confinement_failure", "Actual CPU quota exceeds one core.")
    pid = ready.get("namespace_pid")
    if type(pid) is not int or pid <= 1:
        raise FinlabError("runtime_confinement_failure", "Worker startup declaration is invalid.")
    matches = []
    for host_pid in _text(cgroup / "cgroup.procs").split():
        try:
            status = _text(Path("/proc") / host_pid / "status")
            nspid = next(line.split()[1:] for line in status.splitlines() if line.startswith("NSpid:"))
            if len(nspid) >= 2 and nspid[-1] == str(pid):
                matches.append(host_pid)
        except (FinlabError, StopIteration):
            continue
    if len(matches) != 1:
        raise FinlabError("runtime_confinement_failure", "Cannot identify exactly one namespaced worker.")
    host_pid = matches[0]
    status_fields = dict(line.split(":", 1) for line in
                         _text(Path(f"/proc/{host_pid}/status")).splitlines() if ":" in line)
    if (status_fields.get("Seccomp", "").strip() != "2"
            or status_fields.get("NoNewPrivs", "").strip() != "1"
            or status_fields.get("CapEff", "").strip() != "0000000000000000"):
        raise FinlabError("runtime_confinement_failure", "Worker allocation, privilege or capability policy is absent.")
    from finlab.util import source_fingerprint
    if ready.get("source_fingerprint") != source_fingerprint():
        raise FinlabError("runtime_source_mismatch", "Packaged worker code/assets differ from coordinator code/assets.")
    for namespace in ("user", "mnt", "pid", "net"):
        if os.readlink(f"/proc/{host_pid}/ns/{namespace}") == os.readlink(f"/proc/self/ns/{namespace}"):
            raise FinlabError("runtime_confinement_failure", "Worker shares a forbidden coordinator namespace.")
    input_mounts = {f"/input/{name}" for name in INPUTS[task]}
    expected_mounts = {"/runtime", "/work", "/tmp", "/proc", "/dev"} | input_mounts
    readonly = {"/runtime", "/work", "/work/spec.json", "/work/go.json"} | input_mounts
    writable = {f"/work/{filename}" for filename in (*OUTPUTS[task].values(), "ready.json", "done.json")}
    readonly.update(bind["target"] for bind in setup["library_binds"])
    expected_mounts.update(readonly)
    expected_mounts.update(writable)
    observed = set()
    private_proc = {"/proc/sys", "/proc/sysrq-trigger", "/proc/irq", "/proc/bus"}
    private_devices = {"/dev/null", "/dev/zero", "/dev/full", "/dev/random", "/dev/urandom",
                       "/dev/tty", "/dev/pts", "/dev/shm", "/dev/mqueue"}
    for line in _text(Path(f"/proc/{host_pid}/mountinfo")).splitlines():
        left, right = line.split(" - ", 1)
        fields = left.split()
        filesystem = right.split()[0]
        mountpoint = fields[4]
        if mountpoint in expected_mounts:
            observed.add(mountpoint)
        if mountpoint in readonly and "ro" not in fields[5].split(","):
            raise FinlabError("runtime_confinement_failure", "A runtime or input bind is writable.")
        if mountpoint in writable and ("rw" not in fields[5].split(",") or filesystem != "ext4"):
            raise FinlabError("runtime_confinement_failure", "A declared writable file bind has the wrong filesystem policy.")
        if mountpoint == "/tmp" and (filesystem != "tmpfs" or "rw" not in fields[5].split(",")):
            raise FinlabError("runtime_confinement_failure", "Worker scratch must be a writable private tmpfs.")
        if mountpoint == "/" and "ro" not in fields[5].split(","):
            raise FinlabError("runtime_confinement_failure", "Worker root filesystem is writable.")
        if mountpoint in private_proc and "ro" not in fields[5].split(","):
            raise FinlabError("runtime_confinement_failure", "A private proc restriction is writable.")
        if (mountpoint != "/" and mountpoint not in expected_mounts
                and mountpoint not in private_proc and mountpoint not in private_devices):
            raise FinlabError("runtime_confinement_failure", "Worker has an undeclared filesystem mount.")
    if not expected_mounts <= observed:
        raise FinlabError("runtime_confinement_failure", "Worker mount policy is incomplete.")
    try:
        scratch = os.statvfs(f"/proc/{host_pid}/root/tmp")
        capacity = scratch.f_blocks * scratch.f_frsize
        if capacity <= 0 or capacity > _scratch_bytes(limits.max_worker_output_bytes):
            raise FinlabError("runtime_confinement_failure", "Worker tmpfs exceeds its declared byte capacity.")
        with directory(job_path) as job:
            for filename in (*OUTPUTS[task].values(), "ready.json", "done.json", "go.json", "spec.json"):
                fd = os.open(filename, FILE_FLAGS, dir_fd=job)
                try:
                    expected_inode = regular(fd, single_link=True)
                    actual_inode = os.stat(f"/proc/{host_pid}/root/work/{filename}", follow_symlinks=False)
                    if (actual_inode.st_dev, actual_inode.st_ino) != (expected_inode.st_dev, expected_inode.st_ino):
                        raise FinlabError("runtime_confinement_failure", "Worker file bind differs from its precreated inode.")
                finally:
                    os.close(fd)
    except OSError as exc:
        raise FinlabError("runtime_confinement_failure", "Cannot inspect actual scratch capacity or file-bind identity.") from exc
    return cgroup


def run_worker(session: StoreSession, *, task: str, inputs: dict[str, Path], options: dict,
               cancellation_event: threading.Event | None = None) -> dict[str, Path]:
    """Return output only after owned-cgroup death; cancellation follows that gate.

    The optional event overrides the session request event. Existing callers
    retain their API and automatically inherit RuntimeCoordinator cancellation.
    """
    from finlab.store import _immutable_metadata
    event = cancellation_event if cancellation_event is not None else session.cancellation_event

    def check_cancelled() -> None:
        if event is not None and event.is_set():
            raise FinlabError("command_cancelled", "The command was cancelled.", exit_code=5)

    check_cancelled()
    if task not in OUTPUTS or task not in INPUTS or set(inputs) != set(INPUTS[task]):
        raise FinlabError("invalid_task", "Worker task or input declaration is invalid.", exit_code=2)
    session.require_worker_capacity()
    inspection = readiness(session)
    check_cancelled()
    setup = _setup(session)
    limits = session.config.limits
    # Re-import supplied objects into the guarded store and bind only hash paths.
    verified_inputs = {}
    for name, path in inputs.items():
        check_cancelled()
        media_type = INPUTS[task][name]
        ref = session.publish_file(path, media_type,
                                   max_bytes=limits.max_pdf_bytes if media_type == "application/pdf" else limits.max_worker_output_bytes)
        verified_inputs[name] = session.object_path(ref.sha256)
        if task in {"intake", "ocr", "variant"} and options.get("original_sha256") != ref.sha256:
            raise FinlabError("worker_input_mismatch", "Intake input differs from the declared original hash.")
    spec = {"worker_protocol": "2", "task": task, "options": options,
            "limits": limits.model_dump(mode="json"),
            "inputs": {name: f"/input/{name}" for name in inputs}, "outputs": OUTPUTS[task]}
    payload = canonical_json(spec)
    if len(payload) > 1_048_576:
        raise FinlabError("size_limit", "Worker specification exceeds its bound.", exit_code=5)
    attempt_id, unit, attempt = session.start_attempt(task)
    try:
        with directory(attempt) as fd:
            for name in ("job", "accepted"):
                with child_directory(fd, (name,), create=True):
                    pass
            with child_directory(fd, ("job",)) as job:
                _immutable_metadata(job, "spec.json", payload)
                for filename in (*OUTPUTS[task].values(), "ready.json", "done.json", "go.json"):
                    control = os.open(filename, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                                      0o600, dir_fd=job)
                    try:
                        os.fsync(control)
                    finally:
                        os.close(control)
                os.fsync(job)
    except BaseException:
        session.finish_attempt(attempt_id, "failed", "worker_setup_failed")
        raise
    bwrap = ["/usr/bin/bwrap", "--unshare-all", "--unshare-user", "--die-with-parent", "--new-session", "--clearenv",
             "--ro-bind", setup["runtime_root"], "/runtime", "--dir", "/input",
             "--ro-bind", str(attempt / "job"), "/work",
             "--size", str(_scratch_bytes(limits.max_worker_output_bytes)), "--tmpfs", "/tmp",
             "--proc", "/proc", "--dev", "/dev", "--chdir", "/work"]
    for filename in (*OUTPUTS[task].values(), "ready.json", "done.json"):
        bwrap += ["--bind", str(attempt / "job" / filename), f"/work/{filename}"]
    for filename in ("spec.json", "go.json"):
        bwrap += ["--ro-bind", str(attempt / "job" / filename), f"/work/{filename}"]
    for bind in setup["library_binds"]:
        bwrap += ["--ro-bind", bind["source"], bind["target"]]
    for name, path in verified_inputs.items():
        bwrap += ["--ro-bind", str(path), f"/input/{name}"]
    for key, value in {"HOME": "/tmp", "TMPDIR": "/tmp", "XDG_CACHE_HOME": "/tmp/cache",
                       "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1", "LANG": "C.UTF-8",
                       "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
                       "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}.items():
        bwrap += ["--setenv", key, value]
    bwrap += ["--cap-drop", "ALL", "--remount-ro", "/", setup["interpreter"], "-I", "-B", "-m", "finlab.worker", "/work/spec.json"]
    properties = {"MemoryMax": limits.max_worker_memory_bytes, "MemorySwapMax": 0,
                  "TasksMax": limits.max_worker_tasks, "CPUQuota": "100%",
                  "RuntimeMaxSec": limits.max_worker_seconds, "TimeoutStopSec": 5,
                  "KillMode": "control-group", "LimitCORE": 0,
                  "LimitNOFILE": limits.max_worker_open_files, "LimitCPU": limits.max_worker_seconds,
                  "LimitFSIZE": limits.max_worker_output_bytes, "UMask": "0077",
                  "StandardOutput": "null", "StandardError": "null", "CollectMode": "inactive"}
    command = ["/usr/bin/systemd-run", "--user", "--wait", "--pipe", f"--unit={unit}",
               "--service-type=exec", *[f"--property={key}={value}" for key, value in properties.items()], *bwrap]
    process = None
    cgroup = None
    terminated = False
    try:
        check_cancelled()
        session.guard(write=True)
        session.activate_attempt(attempt_id)
        process = subprocess.Popen(command, env=_manager_env(), stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
        deadline = time.monotonic() + limits.max_worker_seconds + 5
        ready_path = attempt / "job" / "ready.json"
        startup = min(deadline, time.monotonic() + 10)
        while time.monotonic() < startup:
            check_cancelled()
            if process.poll() is not None:
                raise FinlabError("worker_start_failed", "Confined worker failed before startup inspection.", exit_code=5)
            ready = read_control(ready_path)
            if ready is not None:
                break
            time.sleep(0.05)
        else:
            raise FinlabError("worker_start_timeout", "Confined worker did not reach its startup gate.", exit_code=5)
        cgroup = _inspect_job(unit, ready, limits, setup, task, attempt / "job")
        check_cancelled()
        session.guard(write=True)
        write_control(attempt / "job" / "go.json", {"policy_fingerprint": inspection["policy_fingerprint"]})
        done_path = attempt / "job" / "done.json"
        while time.monotonic() < deadline:
            check_cancelled()
            done = read_control(done_path)
            if done is not None:
                if done != {"task_completed": True}:
                    raise FinlabError("worker_output_invalid", "Worker completion signal is invalid.", exit_code=5)
                break
            if process.poll() is not None:
                raise FinlabError("worker_failed", "Worker failed before declaring task completion.", exit_code=5)
            time.sleep(0.05)
        else:
            raise FinlabError("worker_timeout", "Worker exceeded its wall time limit.", exit_code=5)
        terminate_unit(unit, recorded_cgroup=cgroup)
        terminated = True
        process.wait(timeout=6)
        check_cancelled()
        # The intentional SIGKILL marks the service failed, separately from the
        # successfully completed task declared by the bounded done handshake.
        session.guard(write=True)
        if runtime_identity(session) != inspection["runtime_identity"]:
            raise FinlabError("runtime_changed", "Runtime dependencies changed during the job.")
        with directory(attempt / "job") as job:
            permitted = set(OUTPUTS[task].values()) | {"spec.json", "ready.json", "go.json", "done.json"}
            if set(os.listdir(job)) != permitted:
                raise FinlabError("worker_output_invalid", "Worker returned missing or undeclared outputs.", exit_code=5)
            accepted = {}
            for name, filename in OUTPUTS[task].items():
                check_cancelled()
                source = os.open(filename, FILE_FLAGS, dir_fd=job)
                try:
                    regular(source, single_link=True)
                    # Copy to coordinator-only staging after confirmed cgroup termination.
                    with directory(attempt / "accepted") as destination:
                        output = os.open(filename, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                                         0o600, dir_fd=destination)
                        try:
                            from finlab.platforms.filesystem import unchanged
                            before = regular(source)
                            total = 0
                            while chunk := os.read(source, 1_048_576):
                                check_cancelled()
                                total += len(chunk)
                                if total > limits.max_worker_output_bytes:
                                    raise FinlabError("size_limit", "Worker output exceeds byte limit.", exit_code=5)
                                write_all(output, chunk)
                            unchanged(before, os.fstat(source))
                            os.fsync(output)
                        finally:
                            os.close(output)
                        os.fsync(destination)
                    accepted[name] = attempt / "accepted" / filename
                finally:
                    os.close(source)
        check_cancelled()
        session.finish_attempt(attempt_id, "succeeded", "intentional_cgroup_shutdown")
        try:
            release_unit(unit)
        except FinlabError:
            pass  # Durable completed attempt remains safe; retain metadata if release is unavailable.
        return accepted
    except BaseException as exc:
        if process is not None and not terminated:
            # Failure to establish death leaves the durable attempt running for recovery.
            try:
                terminate_unit(unit, recorded_cgroup=cgroup)
            except (FinlabError, OSError, subprocess.SubprocessError):
                raise FinlabError("recovery_blocked", "Worker death requires explicit recovery.") from None
            terminated = True
        if process is not None:
            try:
                process.wait(timeout=6)
            except subprocess.TimeoutExpired:
                process.kill()  # This targets only systemd-run; cgroup death was checked separately.
                process.wait(timeout=2)
        if process is None or terminated:
            reason = exc.code if isinstance(exc, FinlabError) else "coordinator_interrupted"
            session.finish_attempt(attempt_id, "failed", reason)
            try:
                release_unit(unit)
            except FinlabError:
                pass
        raise
