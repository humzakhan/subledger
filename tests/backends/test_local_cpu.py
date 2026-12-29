import json
import os
import platform
import signal
import socket
import subprocess
import sys
import threading
import time
from importlib.metadata import version
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from conftest import METHODS

from subledger.backends import (
    JobHandle,
    JobSpec,
    job_spec_id,
    load_backend,
    load_predictor,
    read_dev_predictions,
    verify_manifest,
)
from subledger.backends import local_cpu as local_cpu_module
from subledger.backends.base import wait_for_job
from subledger.backends.conformance import WORKER_GROUP
from subledger.backends.local_cpu.matching import FEATURES
from subledger.backends.proc import spawn_detached, terminate_tree
from subledger.core import ErrorCode, SubledgerError, sha256_file

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

MODEL_FILES = {
    "majority": {"majority.json"},
    "keyword_rules": {"rules.json"},
    "payee_lookup": {"payee.json"},
    "tfidf_logreg": {"weights.safetensors", "featurizer.json"},
}
COMMON_FILES = {"decision.json", "dev_predictions.parquet"}

# A fresh interpreter: everything but `submit` works on a finished job without loading sklearn.
_NO_SKLEARN = """
import sys
from pathlib import Path

from subledger.backends import JobHandle, JobSpec, load_backend

root = Path(sys.argv[1])
backend = load_backend("local-cpu", project_root=root)
handle = JobHandle(backend="local-cpu", handle_id=sys.argv[2])
backend.capabilities()
backend.estimate(JobSpec.model_validate_json(sys.argv[3]))
backend.status(handle)
backend.logs(handle)
backend.cancel(handle)
backend.fetch_artifacts(handle, root / "again")
assert "sklearn" not in sys.modules
"""

# Runs the worker module with `socket.socket` replaced by a function that raises.
_OFFLINE_WORKER = """
import runpy, socket, ssl, sys
import pyarrow.parquet, scipy.sparse, sklearn.linear_model

def refuse(*args, **kwargs):
    raise AssertionError("network use")

socket.socket = refuse
sys.argv = sys.argv[1:]
runpy.run_module(sys.argv[0], run_name="__main__", alter_sys=True)
"""

# A process that starts a child of its own, records the child's pid, then sleeps.
_PARENT = """
import pathlib, subprocess, sys, time

child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
target = pathlib.Path(sys.argv[1])
target.with_suffix(".tmp").write_text(str(child.pid))
target.with_suffix(".tmp").replace(target)
time.sleep(120)
"""


def _alive(pid: int) -> bool:
    if sys.platform == "win32":
        command = ["tasklist", "/FI", f"PID eq {pid}", "/NH", "/FO", "CSV"]
        return (
            f'"{pid}"' in subprocess.run(command, capture_output=True, text=True, check=True).stdout
        )
    command = ["ps", "-o", "stat=", "-p", str(pid)]
    state = subprocess.run(command, capture_output=True, text=True, check=False).stdout.strip()
    return bool(state) and not state.startswith("Z")


def _wait_until(condition, seconds: float = 30.0) -> None:
    deadline = time.monotonic() + seconds
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.05)


def _worker_pid(root: Path, handle: JobHandle) -> int:
    started = root / ".subledger" / "backends" / "local-cpu" / handle.handle_id / "started.json"
    return json.loads(started.read_text())["pid"]


def _slow_spec(bench) -> JobSpec:
    """The bench job with 160,000 train rows: it runs for several seconds."""
    train = pq.read_table(bench.root / "inputs" / "train.parquet")
    path = bench.root / "inputs" / "slow.parquet"
    pq.write_table(pa.concat_tables([train] * 20_000), path)
    return bench.spec("tfidf_logreg").model_copy(
        update={
            "train_path": "inputs/slow.parquet",
            "train_sha256": sha256_file(path),
            "output_dir": "work/slow",
        }
    )


def _tree(root: Path) -> set[Path]:
    return set(root.rglob("*"))


def test_req_009_07_capabilities(bench, monkeypatch) -> None:
    """REQ-009-07: local, offline, four methods; no sklearn gives the install hint."""
    backend = load_backend("local-cpu", project_root=bench.root)
    capabilities = backend.capabilities()
    assert capabilities.data_leaves_machine is False
    assert capabilities.requires_network is False
    assert capabilities.methods == list(METHODS)
    assert capabilities.hardware == ["cpu"]
    assert capabilities.max_params <= 9_000_000_000
    for name in [n for n in sys.modules if n.split(".")[0] == "sklearn"] or ["sklearn"]:
        monkeypatch.setitem(sys.modules, name, None)
    with pytest.raises(SubledgerError) as caught:
        backend.submit(bench.spec("tfidf_logreg"))
    assert caught.value.code is ErrorCode.E_BACKEND_UNAVAILABLE
    assert caught.value.hint == 'pip install "subledger[train]"'


def test_req_009_08_missing_extra_and_lazy_import(bench, monkeypatch, sklearn_extra) -> None:
    """REQ-009-08: When `sklearn` is not installed, `LocalCpuBackend.capabilities()` MUST report
    `ready = False` with a `not_ready_reason` naming `subledger[train]`, `submit` MUST raise
    `E_BACKEND_UNAVAILABLE`, and `sklearn` MUST NOT be imported by `capabilities`, `estimate`,
    `status`, `logs`, `cancel` or `fetch_artifacts`."""
    handle, _, _ = bench.run("tfidf_logreg")
    spec = bench.spec("tfidf_logreg").model_dump_json()
    command = [sys.executable, "-c", _NO_SKLEARN, str(bench.root), handle.handle_id, spec]
    done = subprocess.run(command, capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr

    backend = load_backend("local-cpu", project_root=bench.root)
    assert backend.capabilities().ready is True
    for name in [n for n in sys.modules if n.split(".")[0] == "sklearn"] or ["sklearn"]:
        monkeypatch.setitem(sys.modules, name, None)
    capabilities = backend.capabilities()
    assert capabilities.ready is False
    assert "subledger[train]" in capabilities.not_ready_reason
    for method in METHODS:
        with pytest.raises(SubledgerError) as caught:
            backend.submit(bench.spec(method))
        assert caught.value.code is ErrorCode.E_BACKEND_UNAVAILABLE


def test_req_009_09_estimate_is_free_and_pure(bench) -> None:
    """REQ-009-09: `LocalCpuBackend.estimate` MUST return `quote_micro_usd = 0` with confidence
    `exact` and MUST NOT create a file."""
    backend = load_backend("local-cpu", project_root=bench.root)
    spec = bench.spec("tfidf_logreg")
    before = _tree(bench.root)
    estimate = backend.estimate(spec)
    assert (estimate.quote_micro_usd, estimate.confidence) == (0, "exact")
    assert _tree(bench.root) == before


@pytest.mark.slow
def test_req_009_10_trains_and_produces_artifacts(bench, sklearn_extra) -> None:
    """REQ-009-10: all four methods succeed and give exactly the section 1.3 files."""
    for method in METHODS:
        _, dest, manifest = bench.run(method)
        expected = MODEL_FILES[method] | COMMON_FILES
        assert {path.name for path in dest.iterdir()} == expected | {"manifest.json"}
        assert {entry.path for entry in manifest.files} == expected
        assert verify_manifest(dest) == manifest
        predictions = read_dev_predictions(dest / "dev_predictions.parquet")
        assert len({row.row_id for row in predictions}) == len(predictions) == 4
        assert all(0.0 <= row.confidence <= 1.0 for row in predictions)


def test_req_009_11_dataset_hash_mismatch_fails(bench, sklearn_extra) -> None:
    """REQ-009-11: The `local-cpu` worker MUST verify `train_sha256` and `dev_sha256` against the
    files before training and MUST end `failed` with message `dataset_hash_mismatch` and no
    artifacts when either differs."""
    backend = load_backend("local-cpu", project_root=bench.root)
    for field in ("train_sha256", "dev_sha256"):
        spec = bench.spec("majority").model_copy(update={field: "0" * 64, "output_dir": field})
        handle = backend.submit(spec)
        status = wait_for_job(backend, handle, timeout_s=120, poll_s=0.05)
        assert (status.state, status.message) == ("failed", "dataset_hash_mismatch")
        assert not (bench.root / field).exists()
        with pytest.raises(SubledgerError) as caught:
            backend.fetch_artifacts(handle, bench.root / "fetched")
        assert caught.value.code is ErrorCode.E_JOB_FAILED
        assert not (bench.root / "fetched").exists()


def test_req_009_12_deterministic_training(new_bench, sklearn_extra) -> None:
    """REQ-009-12: identical JobSpec and data give identical predictions and manifest."""
    first, second = new_bench("first"), new_bench("second")
    for method in METHODS:
        assert first.spec(method) == second.spec(method)
        _, one, _ = first.run(method)
        _, two, _ = second.run(method)
        rows = [
            [
                (row.row_id, row.label, round(row.confidence, 12))
                for row in read_dev_predictions(dest / "dev_predictions.parquet")
            ]
            for dest in (one, two)
        ]
        assert rows[0] == rows[1]
        assert (one / "manifest.json").read_bytes() == (two / "manifest.json").read_bytes()


def test_req_009_13_no_pickle_in_artifacts(bench, sklearn_extra) -> None:
    """REQ-009-13: no pickle, joblib or npy; `featurizer.json` is plain JSON."""
    for method in METHODS:
        bench.run(method)
    suffixes = {path.suffix for path in bench.root.rglob("*") if path.is_file()}
    assert not suffixes & {".pkl", ".pickle", ".joblib", ".npy"}
    featurizer = bench.root / "artifacts" / "tfidf_logreg" / "featurizer.json"
    assert set(json.loads(featurizer.read_text())) == {
        "n_features_log2",
        "ngram_max",
        "text_fields",
        "classes",
    }


def _write_pairs(inputs: Path) -> None:
    """Replace the split pair with synthetic pair rows of both answers."""
    for name in ("train", "dev"):
        rows: list[dict[str, str]] = []
        for i in range(8):
            yes = i % 2 == 0
            features = dict.fromkeys(FEATURES, 1) | {"gap_days": 0 if yes else 3 + i}
            row_input = {"query": "a", "document": "b", "features": features}
            rows.append(
                {
                    "row_id": f"{name}-{i}",
                    "input_json": json.dumps(row_input),
                    "label_json": json.dumps({"match": "yes" if yes else "no"}),
                }
            )
        pq.write_table(pa.Table.from_pylist(rows), inputs / f"{name}.parquet")


def test_req_009_13_pair_logreg_artifact_is_plain_json(new_bench, sklearn_extra) -> None:
    """REQ-009-13: no pickle, joblib or npy in an artifact. The `pair_logreg` model is JSON, has
    the same bytes for the same seed, and is refused once edited."""
    params = {
        "text_fields": "query,document",
        "label_field": "match",
        "labels_json": '["yes","no"]',
        "max_accepted_error": "0.1",
    }
    made: list[Path] = []
    for name in ("first", "second"):
        bench = new_bench(name)
        _write_pairs(bench.root / "inputs")
        backend = load_backend("local-cpu", project_root=bench.root)
        handle = backend.submit(bench.spec("pair_logreg").model_copy(update={"params": params}))
        status = wait_for_job(backend, handle, timeout_s=120, poll_s=0.05)
        assert status.state == "succeeded", status.message
        dest = bench.root / "artifacts" / "pair_logreg"
        backend.fetch_artifacts(handle, dest)
        made.append(dest)
    one, two = made
    assert {path.name for path in one.iterdir()} == {
        "pair_logreg.json",
        "manifest.json",
        *COMMON_FILES,
    }
    for file in ("pair_logreg.json", "manifest.json"):
        assert (one / file).read_bytes() == (two / file).read_bytes()
    model = json.loads((one / "pair_logreg.json").read_bytes())
    assert load_predictor(one)

    model["intercept"] += 1.0
    (one / "pair_logreg.json").write_text(json.dumps(model), "utf-8")
    with pytest.raises(SubledgerError) as caught:
        load_predictor(one)
    assert caught.value.message == "artifact_hash_mismatch"


def test_req_009_17_cancel_ends_process_group(bench, tmp_path, sklearn_extra) -> None:
    """REQ-009-17: `LocalCpuBackend.cancel` MUST end the worker process group, leave the job
    `cancelled`, and be safe to call twice."""
    backend = load_backend("local-cpu", project_root=bench.root)
    handle = backend.submit(_slow_spec(bench))
    try:
        assert backend.status(handle).state == "running"
        pid = _worker_pid(bench.root, handle)
        assert _alive(pid)
        if sys.platform != "win32":
            assert os.getpgid(pid) == pid  # its own group, not the caller's
    finally:
        backend.cancel(handle)
    assert backend.status(handle).state == "cancelled"
    assert not _alive(pid)
    backend.cancel(handle)
    assert backend.status(handle).state == "cancelled"

    # The whole group ends, so a child of the worker does not outlive it.
    record = tmp_path / "child.pid"
    process = spawn_detached(
        [sys.executable, "-c", _PARENT, str(record)], log_path=tmp_path / "parent.log"
    )
    _wait_until(record.exists)
    child = int(record.read_text())
    assert _alive(child)
    terminate_tree(process.pid, is_running=lambda: process.poll() is None)
    process.wait(timeout=30)
    _wait_until(lambda: not _alive(child))


def test_req_009_18_worker_death_reported(bench, monkeypatch, sklearn_extra) -> None:
    """REQ-009-18: When the worker process dies without writing a terminal state, `status` MUST
    report `failed` with message `worker_died`.

    A terminal state that Windows cannot open for a moment is still read, not taken as absent."""
    backend = load_backend("local-cpu", project_root=bench.root)
    finished = backend.submit(bench.spec("majority"))
    wait_for_job(backend, finished, timeout_s=120, poll_s=0.05)
    read_bytes, refused = Path.read_bytes, list[Path]()

    def refuse_once(path: Path) -> bytes:
        if path.name == "done.json" and not refused:
            refused.append(path)
            raise PermissionError(path)
        return read_bytes(path)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_bytes", refuse_once)
        assert backend.status(finished).state == "succeeded"
    assert refused
    handle = backend.submit(_slow_spec(bench))
    try:
        pid = _worker_pid(bench.root, handle)
        if sys.platform == "win32":
            command = ["taskkill", "/F", "/PID", str(pid)]
            subprocess.run(command, capture_output=True, check=True)
        else:
            os.kill(pid, signal.SIGKILL)
        _wait_until(lambda: backend.status(handle).state != "running")
        status = backend.status(handle)
        assert (status.state, status.message) == ("failed", "worker_died")
    finally:
        backend.cancel(handle)
    with pytest.raises(SubledgerError) as caught:
        backend.fetch_artifacts(handle, bench.root / "fetched")
    assert caught.value.code is ErrorCode.E_JOB_FAILED


def test_req_009_19_works_offline(bench, monkeypatch, sklearn_extra) -> None:
    """REQ-009-19: every job succeeds with `socket.socket` replaced by a function that raises,
    in this process and in the worker."""

    def refuse(*args: object, **kwargs: object) -> None:
        msg = "network use"
        raise AssertionError(msg)

    def offline_worker(argv, **kwargs):
        module = argv.index("-m")
        return spawn_detached(
            [*argv[:module], "-c", _OFFLINE_WORKER, *argv[module + 1 :]], **kwargs
        )

    monkeypatch.setattr(local_cpu_module, "spawn_detached", offline_worker)
    monkeypatch.setattr(socket, "socket", refuse)
    for method in METHODS:
        bench.run(method)


def test_req_009_20_output_dir_confined(bench, sklearn_extra) -> None:
    """REQ-009-20: `LocalCpuBackend.submit` MUST raise `E_VALIDATION` for an `output_dir` that
    resolves outside `allowed_root` and MUST write nothing in that case."""
    backend = load_backend("local-cpu", project_root=bench.root)
    for output_dir in ("../escape", "work/../../escape", str(bench.root.parent / "absolute")):
        spec = bench.spec("majority").model_copy(update={"output_dir": output_dir})
        before = _tree(bench.root.parent)
        with pytest.raises(SubledgerError) as caught:
            backend.submit(spec)
        assert caught.value.code is ErrorCode.E_VALIDATION
        assert _tree(bench.root.parent) == before


# The worker, started only after a pause: `cancel` arrives before `started.json` exists.
_LATE_WORKER = """
import runpy, sys, time

time.sleep(2)
sys.argv = sys.argv[1:]
runpy.run_module(sys.argv[0], run_name="__main__", alter_sys=True)
"""


def test_req_009_17_cancel_before_start_stops_the_job(bench, monkeypatch, sklearn_extra) -> None:
    """REQ-009-17: `cancel` MUST leave the job `cancelled`, also before the worker has started."""

    def late_worker(argv, **kwargs):
        module = argv.index("-m")
        return spawn_detached([*argv[:module], "-c", _LATE_WORKER, *argv[module + 1 :]], **kwargs)

    monkeypatch.setattr(local_cpu_module, "spawn_detached", late_worker)
    spec = bench.spec("tfidf_logreg")
    handle = JobHandle(backend="local-cpu", handle_id="lc_" + job_spec_id(spec)[3:])
    directory = bench.root / ".subledger" / "backends" / "local-cpu" / handle.handle_id
    submitter = load_backend("local-cpu", project_root=bench.root)
    thread = threading.Thread(target=submitter.submit, args=(spec,))
    thread.start()
    try:
        _wait_until((directory / "job.json").exists)
        assert not (directory / "started.json").exists()
        backend = load_backend("local-cpu", project_root=bench.root)
        backend.cancel(handle)
        assert backend.status(handle).state == "cancelled"
    finally:
        thread.join()
    assert backend.status(handle).state == "cancelled"
    assert not (bench.root / spec.output_dir).exists()


def test_req_009_18_unreadable_job_spec_fails_the_job(bench, monkeypatch, sklearn_extra) -> None:
    """REQ-009-18: a worker that cannot parse its `JobSpec` writes a terminal state, so `status`
    names the error and does not report `worker_died`."""

    def garbled(argv, **kwargs):
        return spawn_detached(argv, **{**kwargs, "input_data": b"{"})

    monkeypatch.setattr(local_cpu_module, "spawn_detached", garbled)
    backend = load_backend("local-cpu", project_root=bench.root)
    handle = backend.submit(bench.spec("majority"))
    status = wait_for_job(backend, handle, timeout_s=120, poll_s=0.05)
    assert (status.state, status.message) == ("failed", "ValidationError")


def test_req_009_39_manifest_records_versions_and_seeds(bench, sklearn_extra) -> None:
    """REQ-009-39: The `local-cpu` backend MUST record `library_versions` (at least `python`,
    `scikit-learn`, `numpy`) and every seed it uses in its artifact manifest."""
    for method in METHODS:
        _, dest, manifest = bench.run(method)
        versions = manifest.library_versions
        assert versions["python"] == platform.python_version()
        assert versions["scikit-learn"] == version("scikit-learn")
        assert versions["numpy"] == version("numpy")
        assert manifest.seeds == {"seed": 7}
        assert verify_manifest(dest) == manifest
