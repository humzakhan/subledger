"""The M0 in-code backend registry and predictor loading (SPEC-009 1.2). No entry points yet."""

from collections.abc import Callable
from pathlib import Path

from subledger.backends.base import BackendProtocol, Predictor

__all__ = ["list_backends", "load_backend", "load_predictor", "register_backend"]


def register_backend(name: str, factory: Callable[[Path], BackendProtocol]) -> None:
    """Add a backend. `factory` takes the project root."""
    raise NotImplementedError


def list_backends() -> list[str]:
    """Return the registered names, sorted."""
    raise NotImplementedError


def load_backend(name: str, *, project_root: Path) -> BackendProtocol:
    """Build a backend. An unknown name raises `E_BACKEND_UNAVAILABLE`."""
    raise NotImplementedError


def load_predictor(artifact_dir: Path) -> Predictor:
    """Run `verify_manifest`, then load the predictor the manifest names."""
    raise NotImplementedError
