import inspect
from pathlib import Path

import pytest
from pydantic import ValidationError

from subledger.backends import BackendProtocol, Capabilities, load_backend
from subledger.backends.local_cpu import LocalCpuBackend
from subledger.core import ErrorCode, SubledgerError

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
