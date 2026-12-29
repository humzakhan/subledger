"""Backend and predictor discovery through entry points (SPEC-009 1.2, REQ-009-03).

`subledger.backends` names a factory that takes the project root. `subledger.predictors` names a
loader that takes the artifact directory and its verified manifest. Nothing is imported until it is
asked for, so importing this module loads no backend and no ML library.
"""

from collections.abc import Callable, Generator
from contextlib import contextmanager
from importlib.metadata import EntryPoint, entry_points
from pathlib import Path
from typing import Final

from subledger.backends.base import ArtifactManifest, BackendProtocol, Predictor, verify_manifest
from subledger.core import ErrorCode, SubledgerError

__all__ = [
    "is_builtin_predictor",
    "list_backends",
    "load_backend",
    "load_predictor",
    "register_backend",
]

_BACKEND_GROUP: Final = "subledger.backends"
_PREDICTOR_GROUP: Final = "subledger.predictors"
# The predictor names that ship with Subledger, each with the loader its entry point must name.
_BUILTIN_PREDICTORS: Final = {
    "chain": "subledger.pipelines.chain:load_chain_predictor",
    "local-cpu": "subledger.backends.local_cpu.predictor:load_local_predictor",
    "local-cuda": "subledger.backends.local_cuda:load_cuda_predictor",
    "local-mlx": "subledger.backends.local_mlx:load_mlx_predictor",
}

# Backends added at run time, on top of the installed entry points. Tests that add to it restore it.
_BACKENDS: dict[str, Callable[[Path], BackendProtocol]] = {}


def register_backend(name: str, factory: Callable[[Path], BackendProtocol]) -> None:
    """Add a backend. `factory` takes the project root."""
    _BACKENDS[name] = factory


def list_backends() -> list[str]:
    """Return the declared and registered names, sorted. A name is listed even when its module
    is not installed."""
    return sorted({*_BACKENDS, *(point.name for point in entry_points(group=_BACKEND_GROUP))})


def _entry(group: str, name: str, kind: str, known: list[str]) -> EntryPoint:
    """Return the entry point of `name`. `E_BACKEND_UNAVAILABLE` for an unknown name."""
    found = entry_points(group=group, name=name)
    if not found:
        raise SubledgerError(
            ErrorCode.E_BACKEND_UNAVAILABLE,
            f"Unknown {kind} name.",
            f"Use one of these {kind}s: {', '.join(known)}.",
        )
    return next(iter(found))


@contextmanager
def _installed(kind: str) -> Generator[None]:
    """Turn a missing module or attribute of an entry point into `E_BACKEND_UNAVAILABLE`."""
    try:
        yield
    except (ImportError, AttributeError) as err:
        raise SubledgerError(
            ErrorCode.E_BACKEND_UNAVAILABLE, f"The {kind} is not installed."
        ) from err


def load_backend(name: str, *, project_root: Path) -> BackendProtocol:
    """Build a backend. An unknown or uninstalled name raises `E_BACKEND_UNAVAILABLE`."""
    factory = _BACKENDS.get(name)
    if factory is None:
        point = _entry(_BACKEND_GROUP, name, "backend", list_backends())
        with _installed("backend"):
            factory = point.load()
    return factory(project_root)


def is_builtin_predictor(name: str) -> bool:
    """True when `name` is ours and no installed package has put another loader behind it."""
    found = entry_points(group=_PREDICTOR_GROUP, name=name)
    expected = _BUILTIN_PREDICTORS.get(name)
    return bool(found) and all(point.value == expected for point in found)


def load_predictor(artifact_dir: Path) -> Predictor:
    """Run `verify_manifest`, then load the predictor the manifest names."""
    manifest = verify_manifest(artifact_dir)
    known = sorted(point.name for point in entry_points(group=_PREDICTOR_GROUP))
    point = _entry(_PREDICTOR_GROUP, manifest.predictor, "predictor", known)
    with _installed("predictor"):
        loader: Callable[[Path, ArtifactManifest], Predictor] = point.load()
    return loader(artifact_dir, manifest)
