"""The conformance suite that every backend passes (SPEC-009 1.5, cases C-01 to C-14).

A backend passes when every case of `CONFORMANCE_CASES` passes on a subclass of
`BackendConformance`. For a registered backend the subclass only names it and a training method,
and its test module runs each case as its own test:

    class Cuda(BackendConformance):
        backend_name = "local-cuda"
        method = "embedding_head"

    pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

    @pytest.mark.parametrize("case", CONFORMANCE_CASES)
    def test_conformance(case: str, tmp_path: Path) -> None:
        getattr(Cuda(), case)(tmp_path)

Override `make_backend`, `make_job_spec` or `params` when the backend needs more. A name that
`list_backends()` does not know fails the suite. A case is skipped only when the backend's extra is
not installed or its capabilities say it is not ready (no GPU). All data is synthetic. This module
needs pytest; nothing in the package imports it.
"""

# ruff: noqa: S101 - a pytest suite: `assert` is how a case fails

import importlib
import time
from collections.abc import Mapping
from pathlib import Path
from typing import ClassVar, Final

import pytest

from subledger.backends.base import (
    TERMINAL_STATES,
    BackendProtocol,
    Capabilities,
    CostEstimate,
    JobHandle,
    JobSpec,
    JobStatus,
    verify_manifest,
)
from subledger.backends.registry import list_backends, load_backend
from subledger.core import (
    CORE_NETWORK_ALLOWLIST,
    Destination,
    DestinationKind,
    ErrorCode,
    PrivacyClass,
    PrivacyPolicy,
    SubledgerError,
    canonical_json,
    enforce_privacy,
    sha256_file,
)

__all__ = ["CONFORMANCE_CASES", "WORKER_GROUP", "BackendConformance"]

# The `xdist_group` of every test that starts worker processes, so host load cannot time it out.
WORKER_GROUP: Final = "backend-workers"

_POLL_SECONDS = 0.05
_LABELS = ("meals", "office_supplies", "software", "travel", "utilities")
_WORDS = ("cafe", "paper", "cloud", "rail", "power")
_TINY_ROWS = 20
_DEV_ROWS = 5
_RANK = {"queued": 0, "running": 1, "succeeded": 2, "failed": 2, "cancelled": 2}


def _write_rows(path: Path, count: int) -> None:
    """Write `count` synthetic rows with the SPEC-006 1.7 columns. The word decides the label."""
    pa = importlib.import_module("pyarrow")
    parquet = importlib.import_module("pyarrow.parquet")
    kinds = [index % len(_LABELS) for index in range(count)]
    inputs = [
        canonical_json({"description": f"{_WORDS[kind]} vendor {index} ref {index * 7}"}).decode()
        for index, kind in enumerate(kinds)
    ]
    labels = [canonical_json({"category": _LABELS[kind]}).decode() for kind in kinds]
    table = pa.table(
        {
            "row_id": [f"row_{index:08d}" for index in range(count)],
            "input_json": inputs,
            "label_json": labels,
        }
    )
    parquet.write_table(table, path)


def _snapshot(root: Path) -> dict[Path, tuple[int, int]]:
    """Every file and directory under `root` with its size and modification time."""
    return {
        path: (path.stat().st_size, path.stat().st_mtime_ns)
        for path in root.rglob("*")
        if not path.is_dir()
    } | {path: (0, 0) for path in root.rglob("*") if path.is_dir()}


def _extra_missing(err: SubledgerError) -> bool:
    """True when the backend says so itself, or a third-party module is not installed. A broken
    entry point (a wrong module or attribute name in Subledger) is a failure, not a skip."""
    cause = err.__cause__
    if cause is None:
        return True
    if not isinstance(cause, ModuleNotFoundError) or cause.name is None:
        return False
    return cause.name.split(".")[0] != "subledger"


class BackendConformance:
    """Subclass this. `backend_name` and `method` are required."""

    backend_name: ClassVar[str]
    method: ClassVar[str]
    base_model: ClassVar[str] = "none"
    # Added to the default params, or replacing them. A value of None removes the key.
    params: ClassVar[Mapping[str, bool | int | str | None]] = {}
    slow_rows: ClassVar[int] = 100_000
    timeout_seconds: ClassVar[float] = 120.0

    # The project root, where output may go. Set for each case before `make_backend`.
    allowed_root: Path  # pyright: ignore[reportUninitializedInstanceVariable] - `_open` sets it

    def make_backend(self, tmp_path: Path) -> BackendProtocol:
        return load_backend(self.backend_name, project_root=self.allowed_root)

    def make_job_spec(self, tmp_path: Path, *, slow: bool = False) -> JobSpec:
        """A tiny valid job. With `slow`, one that trains for several seconds."""
        name = "slow" if slow else "tiny"
        inputs = self.allowed_root / "inputs" / name
        inputs.mkdir(parents=True, exist_ok=True)
        train, dev = inputs / "train.parquet", inputs / "dev.parquet"
        _write_rows(train, self.slow_rows if slow else _TINY_ROWS)
        _write_rows(dev, _DEV_ROWS)
        defaults: dict[str, bool | int | str] = {
            "text_fields": "description",
            "label_field": "category",
            "labels_json": canonical_json(list(_LABELS)).decode(),
            "payee_field": "description",
            "max_accepted_error": "0.1",
        }
        merged = {**defaults, **self.params}
        return JobSpec(
            schema_version=1,
            run_id="run_conformance",
            task="conformance",
            task_version=1,
            task_spec_hash="ts_conformance",
            privacy_class=PrivacyClass.LOCAL_ONLY,
            backend=self.backend_name,
            base_model=self.base_model,
            method=self.method,
            params={key: value for key, value in merged.items() if value is not None},
            dataset_hash=f"dh_{name}",
            train_path=train.relative_to(self.allowed_root).as_posix(),
            dev_path=dev.relative_to(self.allowed_root).as_posix(),
            train_sha256=sha256_file(train),
            dev_sha256=sha256_file(dev),
            output_dir=f"output/{name}",
            seed=7,
            budget_cap_micro_usd=0,
        )

    def make_bad_hash_spec(self, tmp_path: Path) -> JobSpec:
        """A job whose `train_sha256` does not match the file."""
        return self.make_job_spec(tmp_path).model_copy(update={"train_sha256": "0" * 64})

    def _open(self, tmp_path: Path) -> BackendProtocol:
        self.allowed_root = tmp_path / "project"
        self.allowed_root.mkdir(parents=True, exist_ok=True)
        known = list_backends()
        assert self.backend_name in known, f"unknown backend {self.backend_name!r}, known: {known}"
        try:
            return self.make_backend(tmp_path)
        except SubledgerError as err:
            if err.code is not ErrorCode.E_BACKEND_UNAVAILABLE or not _extra_missing(err):
                raise
            pytest.skip(f"{self.backend_name}: {err.message}")

    def _ready(self, tmp_path: Path) -> BackendProtocol:
        """A backend that can run a job here, else skip."""
        backend = self._open(tmp_path)
        capabilities = backend.capabilities()
        if not capabilities.ready:
            pytest.skip(f"{self.backend_name} is not ready: {capabilities.not_ready_reason}")
        return backend

    def _wait(
        self, backend: BackendProtocol, handle: JobHandle, *, past: str = "running"
    ) -> list[JobStatus]:
        """Poll until the state ranks above `queued` (`past="queued"`) or the job ends."""
        deadline = time.monotonic() + self.timeout_seconds
        seen = [backend.status(handle)]
        while _RANK[seen[-1].state] <= _RANK[past]:
            assert time.monotonic() < deadline, f"still {seen[-1].state} after the suite timeout"
            time.sleep(_POLL_SECONDS)
            seen.append(backend.status(handle))
        return seen

    def test_conf_01_capabilities(self, tmp_path: Path) -> None:
        backend = self._open(tmp_path)
        assert isinstance(backend, BackendProtocol)
        capabilities = Capabilities.model_validate(backend.capabilities().model_dump())
        assert isinstance(capabilities.data_leaves_machine, bool)
        assert capabilities.name == self.backend_name
        assert capabilities.ready or capabilities.not_ready_reason

    def test_conf_02_estimate(self, tmp_path: Path) -> None:
        backend = self._open(tmp_path)
        spec = self.make_job_spec(tmp_path)
        before = _snapshot(tmp_path)
        estimate = backend.estimate(spec)
        assert backend.estimate(spec) == estimate
        assert isinstance(estimate.quote_micro_usd, int)
        assert estimate.quote_micro_usd >= 0
        assert _snapshot(tmp_path) == before

    def test_conf_03_first_status(self, tmp_path: Path) -> None:
        backend = self._ready(tmp_path)
        handle = backend.submit(self.make_job_spec(tmp_path, slow=True))
        try:
            assert backend.status(handle).state in ("queued", "running")
        finally:
            backend.cancel(handle)

    def test_conf_04_status_monotonic(self, tmp_path: Path) -> None:
        backend = self._ready(tmp_path)
        handle = backend.submit(self.make_job_spec(tmp_path))
        states = [status.state for status in self._wait(backend, handle)]
        states += [backend.status(handle).state for _ in range(3)]
        assert [_RANK[state] for state in states] == sorted(_RANK[state] for state in states)
        assert len({state for state in states if state in TERMINAL_STATES}) == 1

    def test_conf_05_tiny_job_succeeds(self, tmp_path: Path) -> None:
        backend = self._ready(tmp_path)
        handle = backend.submit(self.make_job_spec(tmp_path))
        status = self._wait(backend, handle)[-1]
        assert status.state == "succeeded", status.message

    def test_conf_06_logs_resume(self, tmp_path: Path) -> None:
        backend = self._ready(tmp_path)
        handle = backend.submit(self.make_job_spec(tmp_path))
        lines: list[str] = []
        offset = 0
        deadline = time.monotonic() + self.timeout_seconds
        ended = False
        while not ended:
            assert time.monotonic() < deadline, "the job did not end"
            ended = backend.status(handle).state in TERMINAL_STATES
            chunk = backend.logs(handle, offset)  # one more read after the job ended
            lines += chunk.lines
            offset = chunk.next_offset
            time.sleep(_POLL_SECONDS)
        assert lines == backend.logs(handle).lines
        assert lines or not backend.capabilities().supports_logs
        again = backend.logs(handle, offset)
        assert (again.lines, again.next_offset) == ([], offset)

    def test_conf_07_cancel(self, tmp_path: Path) -> None:
        backend = self._ready(tmp_path)
        running = backend.submit(self.make_job_spec(tmp_path, slow=True))
        try:
            assert self._wait(backend, running, past="queued")[-1].state == "running"
        finally:
            backend.cancel(running)
        assert self._wait(backend, running)[-1].state == "cancelled"
        backend.cancel(running)
        assert backend.status(running).state == "cancelled"

        done = backend.submit(self.make_job_spec(tmp_path))
        assert self._wait(backend, done)[-1].state == "succeeded"
        backend.cancel(done)
        assert backend.status(done).state == "succeeded"

    def test_conf_08_fetch_artifacts(self, tmp_path: Path) -> None:
        backend = self._ready(tmp_path)
        dest = self.allowed_root / "fetched"
        running = backend.submit(self.make_job_spec(tmp_path, slow=True))
        try:
            with pytest.raises(SubledgerError) as caught:
                backend.fetch_artifacts(running, dest)
            assert caught.value.code is ErrorCode.E_JOB_NOT_FINISHED
        finally:
            backend.cancel(running)

        done = backend.submit(self.make_job_spec(tmp_path))
        assert self._wait(backend, done)[-1].state == "succeeded"
        manifest = backend.fetch_artifacts(done, dest)
        assert verify_manifest(dest) == manifest

    def test_conf_09_quote_above_cap(self, tmp_path: Path) -> None:
        """`submit` takes its quote from `estimate`, so a raised estimate must refuse the job."""
        backend = self._ready(tmp_path)
        spec = self.make_job_spec(tmp_path)

        def above_cap(job: JobSpec) -> CostEstimate:
            quote = job.budget_cap_micro_usd + 1
            return CostEstimate(quote_micro_usd=quote, confidence="exact", basis="conformance")

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(backend, "estimate", above_cap)
            with pytest.raises(SubledgerError) as caught:
                backend.submit(spec)
        assert caught.value.code is ErrorCode.E_BUDGET_WOULD_EXCEED

    def test_conf_10_cost_within_cap(self, tmp_path: Path) -> None:
        backend = self._ready(tmp_path)
        spec = self.make_job_spec(tmp_path)
        statuses = self._wait(backend, backend.submit(spec))
        assert all((s.cost_micro_usd or 0) <= spec.budget_cap_micro_usd for s in statuses)

    def test_conf_11_unknown_handle(self, tmp_path: Path) -> None:
        backend = self._open(tmp_path)
        for handle_id in ("unknown", "../../unknown"):
            handle = JobHandle(backend=self.backend_name, handle_id=handle_id)
            calls = (
                lambda h=handle: backend.status(h),
                lambda h=handle: backend.logs(h),
                lambda h=handle: backend.cancel(h),
                lambda h=handle: backend.fetch_artifacts(h, self.allowed_root / "fetched"),
            )
            for call in calls:
                with pytest.raises(SubledgerError) as caught:
                    call()
                assert caught.value.code is ErrorCode.E_JOB_NOT_FOUND

    def test_conf_12_output_dir_confined(self, tmp_path: Path) -> None:
        backend = self._ready(tmp_path)
        spec = self.make_job_spec(tmp_path)
        for output_dir in ("../outside", (tmp_path / "outside").as_posix()):
            before = _snapshot(tmp_path)
            with pytest.raises(SubledgerError) as caught:
                backend.submit(spec.model_copy(update={"output_dir": output_dir}))
            assert caught.value.code is ErrorCode.E_VALIDATION
            assert _snapshot(tmp_path) == before

    def test_conf_13_bad_dataset_hash(self, tmp_path: Path) -> None:
        backend = self._ready(tmp_path)
        spec = self.make_bad_hash_spec(tmp_path)
        handle = backend.submit(spec)
        status = self._wait(backend, handle)[-1]
        assert (status.state, status.message) == ("failed", "dataset_hash_mismatch")
        assert not list((self.allowed_root / spec.output_dir).rglob("*"))
        with pytest.raises(SubledgerError):
            backend.fetch_artifacts(handle, self.allowed_root / "fetched")
        assert not (self.allowed_root / "fetched").exists()

    def test_conf_14_privacy(self, tmp_path: Path) -> None:
        capabilities = self._open(tmp_path).capabilities()
        local_only = PrivacyPolicy.model_validate({"class": PrivacyClass.LOCAL_ONLY})
        destination = Destination(
            kind=DestinationKind.BACKEND,
            name=capabilities.name,
            data_leaves_machine=capabilities.data_leaves_machine,
            requires_network=capabilities.requires_network,
        )
        trusted = capabilities.name in CORE_NETWORK_ALLOWLIST
        if capabilities.data_leaves_machine or (capabilities.requires_network and not trusted):
            with pytest.raises(SubledgerError) as caught:
                enforce_privacy(local_only, destination)
            assert caught.value.code is ErrorCode.E_PRIVACY_REFUSED
        else:
            enforce_privacy(local_only, destination)
        if not trusted:  # the same backend, were it to need the network
            with pytest.raises(SubledgerError) as caught:
                enforce_privacy(
                    local_only, destination.model_copy(update={"requires_network": True})
                )
            assert caught.value.code is ErrorCode.E_PRIVACY_REFUSED


CONFORMANCE_CASES: Final = tuple(
    sorted(name for name in vars(BackendConformance) if name.startswith("test_conf_"))
)
