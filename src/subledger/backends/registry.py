"""The M0 in-code backend registry and predictor loading (SPEC-009 1.2). No entry points yet."""

from collections.abc import Callable
from pathlib import Path

from subledger.backends.base import BackendProtocol, Predictor, verify_manifest
from subledger.backends.local_cpu import BACKEND_NAME, LocalCpuBackend
from subledger.backends.local_cpu.predictor import load_local_predictor
from subledger.core import ErrorCode, SubledgerError

__all__ = ["list_backends", "load_backend", "load_predictor", "register_backend"]


# The one module-level registry SPEC-009 1.2 names. Tests that add to it restore it.
_BACKENDS: dict[str, Callable[[Path], BackendProtocol]] = {BACKEND_NAME: LocalCpuBackend}


def register_backend(name: str, factory: Callable[[Path], BackendProtocol]) -> None:
    """Add a backend. `factory` takes the project root."""
    _BACKENDS[name] = factory


def list_backends() -> list[str]:
    """Return the registered names, sorted."""
    return sorted(_BACKENDS)


def load_backend(name: str, *, project_root: Path) -> BackendProtocol:
    """Build a backend. An unknown name raises `E_BACKEND_UNAVAILABLE`."""
    factory = _BACKENDS.get(name)
    if factory is None:
        known = ", ".join(list_backends())
        raise SubledgerError(
            ErrorCode.E_BACKEND_UNAVAILABLE,
            "Unknown backend name.",
            f"Use one of these backends: {known}.",
        )
    return factory(project_root)


def load_predictor(artifact_dir: Path) -> Predictor:
    """Run `verify_manifest`, then load the predictor the manifest names."""
    manifest = verify_manifest(artifact_dir)
    if manifest.predictor != BACKEND_NAME:
        raise SubledgerError(ErrorCode.E_BACKEND_UNAVAILABLE, "Unknown predictor name.")
    return load_local_predictor(artifact_dir, manifest)
