"""REQ-009-03 and REQ-009-23: entry-point discovery and a light import."""

import inspect
import subprocess
import sys
from importlib.metadata import entry_points
from importlib.util import find_spec
from pathlib import Path
from types import ModuleType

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


def test_req_009_03_entry_points_are_factories(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-009-03, SPEC-009 1.2: An entry point in `subledger.backends` names a factory
    `(project_root: Path) -> Backend`; the fake backend's is
    `subledger.testing.fake_backend:make_fake_backend`."""
    # Every installed target can be called with the project root alone.
    for point in entry_points(group="subledger.backends"):
        if find_spec(point.module) is not None:
            inspect.signature(point.load()).bind(tmp_path)

    # The fake backend is built by a later slice, so a stand-in module plays its factory.
    built = object()
    roots: list[Path] = []

    def make_fake_backend(project_root: Path) -> object:
        roots.append(project_root)
        return built

    stand_in = ModuleType("subledger.testing.fake_backend")
    monkeypatch.setattr(stand_in, "make_fake_backend", make_fake_backend, raising=False)
    monkeypatch.setitem(sys.modules, stand_in.__name__, stand_in)
    assert load_backend("fake", project_root=tmp_path) is built
    assert roots == [tmp_path]


def test_req_009_23_import_is_light() -> None:
    """REQ-009-23: Importing `subledger.backends` and `subledger.backends.registry` MUST NOT import
    `sklearn`, `scipy` or `pyarrow`."""
    done = subprocess.run(
        [sys.executable, "-c", _LIGHT], capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stderr
