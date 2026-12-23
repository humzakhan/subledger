import inspect
from pathlib import Path
from typing import override

import pytest
from pydantic import ValidationError

from subledger.backends import (
    BackendProtocol,
    Capabilities,
    JobHandle,
    JobSpec,
    job_spec_id,
    load_backend,
)
from subledger.backends.base import wait_for_job
from subledger.backends.local_cpu import LocalCpuBackend
from subledger.core import ErrorCode, PrivacyClass, SubledgerError
from subledger.testing.fake_backend import FakeBackend

SIGNATURES = {
    "capabilities": ["self"],
    "estimate": ["self", "job"],
    "submit": ["self", "job"],
    "status": ["self", "handle"],
    "logs": ["self", "handle", "offset"],
    "cancel": ["self", "handle"],
    "fetch_artifacts": ["self", "handle", "dest"],
}


def test_req_009_01_protocol_shape(tmp_path: Path) -> None:
    """REQ-009-01: a runtime-checkable Protocol with exactly the seven methods of section 1.1."""
    methods = {name for name in vars(BackendProtocol) if not name.startswith("_")}
    assert methods == set(SIGNATURES)
    for name, parameters in SIGNATURES.items():
        for owner in (BackendProtocol, LocalCpuBackend):
            assert list(inspect.signature(getattr(owner, name)).parameters) == parameters
    assert isinstance(LocalCpuBackend(tmp_path), BackendProtocol)
    assert Capabilities.model_fields["data_leaves_machine"].is_required()
    values = LocalCpuBackend(tmp_path).capabilities().model_dump()
    del values["data_leaves_machine"]
    with pytest.raises(ValidationError):
        Capabilities.model_validate(values)
    with pytest.raises(SubledgerError) as caught:
        load_backend("nope", project_root=tmp_path)
    assert caught.value.code is ErrorCode.E_BACKEND_UNAVAILABLE
    assert "local-cpu" in caught.value.hint


def _values() -> dict[str, object]:
    return {
        "schema_version": 1,
        "run_id": "run_synthetic",
        "task": "classify-expense",
        "task_version": 1,
        "task_spec_hash": "ts_synthetic",
        "privacy_class": "local_only",
        "backend": "local-cpu",
        "base_model": "none",
        "method": "majority",
        "params": {"b": 2, "a": "x"},
        "dataset_hash": "dh_synthetic",
        "train_path": "inputs/train.parquet",
        "dev_path": "inputs/dev.parquet",
        "train_sha256": "0" * 64,
        "dev_sha256": "1" * 64,
        "output_dir": "work",
        "seed": 7,
        "budget_cap_micro_usd": 0,
    }


def test_req_009_04_jobspec_strictness() -> None:
    """REQ-009-04: `JobSpec` MUST reject extra fields, a float anywhere in `params`, a float or
    negative `budget_cap_micro_usd`, and a missing `privacy_class`."""
    JobSpec.model_validate(_values())
    bad: list[dict[str, object]] = [
        _values() | {"extra": 1},
        _values() | {"params": {"c": 1.0}},
        _values() | {"params": {"c": [1.5]}},
        _values() | {"params": {"c": {"d": 1.5}}},
        _values() | {"budget_cap_micro_usd": 1.0},
        _values() | {"budget_cap_micro_usd": -1},
        {key: value for key, value in _values().items() if key != "privacy_class"},
    ]
    for values in bad:
        with pytest.raises(ValidationError):
            JobSpec.model_validate(values)


def test_req_009_05_job_spec_id_stability() -> None:
    """REQ-009-05: `job_spec_id` MUST be unchanged by `params` key order and MUST change when any
    field changes."""
    spec = JobSpec.model_validate(_values())
    reordered = JobSpec.model_validate(_values() | {"params": {"a": "x", "b": 2}})
    assert job_spec_id(reordered) == job_spec_id(spec)
    changes: dict[str, object] = {
        "schema_version": 2,
        "run_id": "run_other",
        "task": "other",
        "task_version": 2,
        "task_spec_hash": "ts_other",
        "privacy_class": PrivacyClass.PUBLIC,
        "backend": "fake",
        "base_model": "other",
        "method": "other",
        "params": {"b": 3, "a": "x"},
        "dataset_hash": "dh_other",
        "train_path": "inputs/other.parquet",
        "dev_path": "inputs/other.parquet",
        "train_sha256": "2" * 64,
        "dev_sha256": "3" * 64,
        "output_dir": "other",
        "seed": 8,
        "budget_cap_micro_usd": 1,
    }
    assert set(changes) == set(JobSpec.model_fields)
    ids = {job_spec_id(spec.model_copy(update={name: new})) for name, new in changes.items()}
    assert len(ids) == len(changes)
    assert job_spec_id(spec) not in ids


class _Endless(FakeBackend):
    """A job that never ends; `cancel` is counted and then fails, as a broken backend might."""

    def __init__(self) -> None:
        super().__init__(finish_after_polls=10**9)
        self.cancels = 0

    @override
    def cancel(self, handle: JobHandle) -> None:
        self.cancels += 1
        raise OSError("cancel failed")


def test_req_009_17_wait_for_job_cancels_on_timeout() -> None:
    """SPEC-009 1.1: on timeout `wait_for_job` tries cancel and raises `E_JOB_TIMEOUT`; an error
    raised by that cancel never replaces the first error."""
    backend = _Endless()
    handle = backend.submit(JobSpec.model_validate(_values()))
    with pytest.raises(SubledgerError) as caught:
        wait_for_job(backend, handle, timeout_s=0.05, poll_s=0.01)
    assert caught.value.code is ErrorCode.E_JOB_TIMEOUT
    assert backend.cancels == 1
