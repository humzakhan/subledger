"""Allowlisted worker dispatch, invoked only inside the confined runtime bundle."""

from __future__ import annotations

import os
import resource
import sys
import time
import uuid
from pathlib import Path

from finlab.config import Limits
from finlab.errors import FinlabError
from finlab.platforms.filesystem import FILE_FLAGS, directory, read_json_path, regular, write_all
from finlab.util import canonical_json


def _signal(name: str, value: dict) -> None:
    payload = canonical_json(value)
    if len(payload) > 4096:
        raise FinlabError("worker_signal_limit", "Worker lifecycle signal exceeds its bound.")
    with directory(Path("/work")) as parent:
        temporary = f"signal-{uuid.uuid4().hex}"
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent)
        try:
            write_all(fd, payload)
            os.fsync(fd)
        finally:
            os.close(fd)
        os.link(temporary, name, src_dir_fd=parent, dst_dir_fd=parent, follow_symlinks=False)
        os.unlink(temporary, dir_fd=parent)
        os.fsync(parent)


def dispatch(spec: dict) -> None:
    """Parse a bounded task spec and emit only declared task artifacts."""
    if set(spec) != {"worker_protocol", "task", "inputs", "outputs", "options", "limits"} or spec["worker_protocol"] != "1":
        raise FinlabError("invalid_worker_spec", "Worker specification has an invalid protocol.")
    limits = Limits.model_validate(spec["limits"])
    resource.setrlimit(resource.RLIMIT_NOFILE, (limits.max_worker_open_files,) * 2)
    resource.setrlimit(resource.RLIMIT_CPU, (limits.max_worker_seconds,) * 2)
    resource.setrlimit(resource.RLIMIT_FSIZE, (limits.max_worker_output_bytes,) * 2)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    # Wait for actual job-limit and namespace inspection before loading PDF libraries.
    from finlab.util import source_fingerprint
    _signal("ready.json", {"namespace_pid": os.getpid(), "source_fingerprint": source_fingerprint()})
    end = time.monotonic() + min(15, limits.max_worker_seconds)
    while time.monotonic() < end:
        try:
            gate = read_json_path(Path("/work/go.json"), 4096)
            if set(gate) != {"policy_fingerprint"} or not isinstance(gate["policy_fingerprint"], str):
                raise FinlabError("invalid_worker_gate", "Worker startup gate is invalid.")
            break
        except FileNotFoundError:
            time.sleep(0.05)
    else:
        raise FinlabError("worker_gate_timeout", "Worker startup was not authorized.")
    task = spec["task"]
    options = spec["options"]
    if task == "intake":
        from finlab.intake import extract_native
        if spec["inputs"] != {"original": "/input/original"} or spec["outputs"] != {"evidence": "evidence.json"}:
            raise FinlabError("invalid_worker_spec", "Intake input/output declarations differ.")
        if set(options) != {"document_id", "original_sha256", "limits"} or options["limits"] != spec["limits"]:
            raise FinlabError("invalid_worker_spec", "Intake options differ from its hard limits.")
        evidence = extract_native(Path("/input/original"), document_id=options["document_id"],
                                  original_sha256=options["original_sha256"], limits=limits)
        payload = canonical_json(evidence)
        if len(payload) > limits.max_worker_output_bytes:
            raise FinlabError("size_limit", "Evidence exceeds output byte limit.")
        Path("/work/evidence.json").write_bytes(payload)
    elif task == "render":
        from finlab.synth.render import render_pdf
        if spec["inputs"] != {"truth": "/input/truth"} or spec["outputs"] != {"pdf": "statement.pdf"} or set(options) != {"family_id"}:
            raise FinlabError("invalid_worker_spec", "Render declarations are invalid.")
        truth = read_json_path(Path("/input/truth"), limits.max_worker_output_bytes)
        render_pdf(truth, Path("/work/statement.pdf"), family_id=options["family_id"])
    else:
        raise FinlabError("invalid_task", "Worker task is not allowlisted.")
    with directory(Path("/work")) as parent:
        for filename in spec["outputs"].values():
            fd = os.open(filename, FILE_FLAGS, dir_fd=parent)
            try:
                info = regular(fd, single_link=True)
                if info.st_size > limits.max_worker_output_bytes:
                    raise FinlabError("size_limit", "Worker output exceeds its byte bound.")
                os.fsync(fd)
            finally:
                os.close(fd)
        os.fsync(parent)
    _signal("done.json", {"task_completed": True})
    # Keep unit state inspectable until coordinator targets this recorded cgroup.
    # Outputs are closed and never edited after the completion signal.
    end = time.monotonic() + limits.max_worker_seconds
    while time.monotonic() < end:
        time.sleep(0.1)
    raise FinlabError("worker_shutdown_timeout", "Coordinator did not terminate the completed worker.")


def main() -> None:
    # Service output is /dev/null, but retain payload-free handling even when misused.
    try:
        if sys.argv[1:] != ["/work/spec.json"]:
            raise FinlabError("invalid_worker_invocation", "Worker requires its confined task specification.")
        if os.environ.get("TMPDIR") != "/tmp" or os.getcwd() != "/work":
            raise FinlabError("invalid_worker_environment", "Worker confinement environment is missing.")
        dispatch(read_json_path(Path("/work/spec.json"), 1_048_576))
    except Exception:
        raise SystemExit(5) from None


if __name__ == "__main__":
    main()
