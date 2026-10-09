"""Allowlisted worker dispatch, invoked only inside the confined runtime bundle."""

from __future__ import annotations

import os
import resource
import sys
import time
from pathlib import Path

from finlab.config import Limits
from finlab.errors import FinlabError
from finlab.platforms.allocation import confine_allocations
from finlab.platforms.filesystem import FILE_FLAGS, directory, read_json_path, regular, unchanged, write_all
from finlab.platforms.signals import read_control, write_control
from finlab.util import canonical_json


def _signal(name: str, value: dict) -> None:
    write_control(Path("/work") / name, value)


def _copy_rendered(source: Path, limit: int) -> None:
    """Copy a newly rendered tmpfs PDF into the sole precreated host output inode."""
    with directory(source.parent) as parent:
        fd = os.open(source.name, FILE_FLAGS, dir_fd=parent)
        try:
            before = regular(fd, single_link=True)
            if before.st_size > limit:
                raise FinlabError("size_limit", "Rendered PDF exceeds its output byte bound.")
            with directory(Path("/work")) as work:
                destination = os.open("statement.pdf", os.O_WRONLY | os.O_TRUNC | os.O_NOFOLLOW, dir_fd=work)
                try:
                    regular(destination, single_link=True)
                    total = 0
                    while chunk := os.read(fd, 1_048_576):
                        total += len(chunk)
                        if total > limit:
                            raise FinlabError("size_limit", "Rendered PDF exceeds its output byte bound.")
                        write_all(destination, chunk)
                    unchanged(before, os.fstat(fd))
                    os.fsync(destination)
                finally:
                    os.close(destination)
        finally:
            os.close(fd)


def dispatch(spec: dict) -> None:
    """Parse a bounded task spec and emit only declared task artifacts."""
    if set(spec) != {"worker_protocol", "task", "inputs", "outputs", "options", "limits"} or spec["worker_protocol"] != "2":
        raise FinlabError("invalid_worker_spec", "Worker specification has an invalid protocol.")
    limits = Limits.model_validate(spec["limits"])
    resource.setrlimit(resource.RLIMIT_NOFILE, (limits.max_worker_open_files,) * 2)
    resource.setrlimit(resource.RLIMIT_CPU, (limits.max_worker_seconds,) * 2)
    resource.setrlimit(resource.RLIMIT_FSIZE, (limits.max_worker_output_bytes,) * 2)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    confine_allocations()
    # Wait for actual job-limit and namespace inspection before loading PDF libraries.
    from finlab.util import source_fingerprint
    _signal("ready.json", {"namespace_pid": os.getpid(), "source_fingerprint": source_fingerprint()})
    end = time.monotonic() + min(15, limits.max_worker_seconds)
    while time.monotonic() < end:
        gate = read_control(Path("/work/go.json"))
        if gate is not None:
            if set(gate) != {"policy_fingerprint"} or not isinstance(gate["policy_fingerprint"], str):
                raise FinlabError("invalid_worker_gate", "Worker startup gate is invalid.")
            break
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
    elif task == "ocr":
        from finlab.ocr import extract_ocr, inspect_model_bundle
        if (spec["inputs"] != {"original": "/input/original"}
                or spec["outputs"] != {"evidence": "evidence.json"}
                or set(options) != {"document_id", "original_sha256", "limits", "artifacts_subdir", "manifest_sha256"}
                or options["limits"] != spec["limits"]):
            raise FinlabError("invalid_worker_spec", "OCR declarations are invalid.")
        import re
        if not isinstance(options["artifacts_subdir"], str) or not re.fullmatch(
                r"models/[A-Za-z0-9][A-Za-z0-9_-]{0,63}", options["artifacts_subdir"]):
            raise FinlabError("invalid_worker_spec", "OCR model directory is invalid.")
        artifact_path = Path("/runtime") / options["artifacts_subdir"]
        inspect_model_bundle(artifact_path, expected_manifest_sha256=options["manifest_sha256"], check_owner=False)
        evidence = extract_ocr(Path("/input/original"), document_id=options["document_id"],
            original_sha256=options["original_sha256"], limits=limits, artifacts_path=artifact_path, check_model_owner=False)
        payload = canonical_json(evidence)
        if len(payload) > limits.max_worker_output_bytes:
            raise FinlabError("size_limit", "OCR evidence exceeds its output limit.")
        Path("/work/evidence.json").write_bytes(payload)
    elif task == "render":
        from finlab.synth.render import render_pdf
        if (spec["inputs"] != {"truth": "/input/truth"} or spec["outputs"] != {"pdf": "statement.pdf"}
                or "family_id" not in options or set(options) - {"family_id", "layout_name", "template_options"}):
            raise FinlabError("invalid_worker_spec", "Render declarations are invalid.")
        truth = read_json_path(Path("/input/truth"), limits.max_worker_output_bytes)
        try:
            render_pdf(truth, Path("/tmp/statement.pdf"), family_id=options["family_id"],
                       layout_name=options.get("layout_name"),
                       template_options=options.get("template_options"))
            _copy_rendered(Path("/tmp/statement.pdf"), limits.max_worker_output_bytes)
        except OSError as exc:
            raise FinlabError("worker_scratch_failed", "Bounded rendering scratch or output could not be written.") from exc
    elif task == "variant":
        from finlab.synth.variants import scan_pdf
        if (spec["inputs"] != {"original": "/input/original"}
                or spec["outputs"] != {"pdf": "statement.pdf"}
                or set(options) != {"original_sha256", "preset", "seed"}):
            raise FinlabError("invalid_worker_spec", "Variant declarations are invalid.")
        scan_pdf(Path("/input/original"), Path("/tmp/statement.pdf"),
                 preset=options["preset"], seed=options["seed"], limits=limits)
        _copy_rendered(Path("/tmp/statement.pdf"), limits.max_worker_output_bytes)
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
