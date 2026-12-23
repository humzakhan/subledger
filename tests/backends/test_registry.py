"""REQ-009-03 and REQ-009-23: entry-point discovery and a light import."""

import subprocess
import sys
from importlib.metadata import entry_points
from pathlib import Path

import pytest

from subledger.backends.local_cpu import LocalCpuBackend
from subledger.backends.registry import list_backends, load_backend
from subledger.core.errors import ErrorCode, SubledgerError

_LIGHT = """
import sys
import subledger.backends
import subledger.backends.registry

heavy = sorted({name.split(".")[0] for name in sys.modules} & {"sklearn", "scipy", "pyarrow"})
assert not heavy, heavy
"""


def test_req_009_03_entry_point_discovery(tmp_path: Path) -> None:
    """REQ-009-03: `load_backend` MUST load `local-cpu` through the `subledger.backends`
    entry-point group and MUST raise `E_BACKEND_UNAVAILABLE` for an unknown name, with the known
    names in the hint."""
    declared = {point.name for point in entry_points(group="subledger.backends")}
    assert {"local-cpu", "fake", "local-cuda", "local-mlx"} <= declared
    assert declared <= set(list_backends())
    predictors = {point.name for point in entry_points(group="subledger.predictors")}
    assert {"local-cpu", "fake", "local-cuda", "local-mlx"} <= predictors

    assert isinstance(load_backend("local-cpu", project_root=tmp_path), LocalCpuBackend)
    with pytest.raises(SubledgerError) as caught:
        load_backend("no-such-backend", project_root=tmp_path)
    assert caught.value.code is ErrorCode.E_BACKEND_UNAVAILABLE
    assert all(name in caught.value.hint for name in list_backends())


def test_req_009_23_import_is_light() -> None:
    """REQ-009-23: Importing `subledger.backends` and `subledger.backends.registry` MUST NOT import
    `sklearn`, `scipy` or `pyarrow`."""
    done = subprocess.run(
        [sys.executable, "-c", _LIGHT], capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stderr
