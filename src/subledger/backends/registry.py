"""Backend and predictor discovery through entry points (SPEC-009 1.2, REQ-009-03).

`subledger.backends` names a factory that takes the project root. `subledger.predictors` names a
loader that takes the artifact directory and its verified manifest. Nothing is imported until it is
asked for, so importing this module loads no backend and no ML library.
"""

import json
from collections.abc import Callable, Generator, Mapping, Sequence
from contextlib import contextmanager
from copy import deepcopy
from importlib.metadata import EntryPoint
from pathlib import Path
from typing import Final

from pydantic import ValidationError

from subledger.backends.base import (
    MANIFEST_FILE,
    MEMBERS_DIR,
    ArtifactManifest,
    ArtifactMember,
    BackendProtocol,
    Predictor,
    verify_manifest,
)
from subledger.backends.builtin_predictors import PREDICTOR_GROUP
from subledger.backends.installed import installed
from subledger.core import ErrorCode, SubledgerError
from subledger.core.ids import canonical_json, sha256_bytes
from subledger.core.types import JsonValue

__all__ = [
    "list_backends",
    "load_backend",
    "load_predictor",
    "read_listed_manifest",
    "read_member_manifest",
    "register_backend",
]

_BACKEND_GROUP: Final = "subledger.backends"

# Backends added at run time, on top of the installed entry points. Tests that add to it restore it.
_BACKENDS: dict[str, Callable[[Path], BackendProtocol]] = {}


def register_backend(name: str, factory: Callable[[Path], BackendProtocol]) -> None:
    """Add a backend. `factory` takes the project root."""
    _BACKENDS[name] = factory


def list_backends() -> list[str]:
    """Return the declared and registered names, sorted. A name is listed even when its module
    is not installed."""
    return sorted({*_BACKENDS, *(point.name for point in installed(_BACKEND_GROUP)[0])})


def _entry(group: str, name: str, kind: str, known: list[str]) -> EntryPoint:
    """Return the entry point of `name`. `E_BACKEND_UNAVAILABLE` for an unknown name."""
    found = [point for point in installed(group)[0] if point.name == name]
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


def _changed() -> SubledgerError:
    message = "The artifact changed after it was checked."
    return SubledgerError(ErrorCode.E_VALIDATION, message)


def read_listed_manifest(directory: Path, manifest_sha256: str) -> ArtifactManifest:
    """Return the manifest in `directory`, read once, from bytes that have the listed hash.
    `E_VALIDATION` for any other bytes."""
    try:
        content = (directory / MANIFEST_FILE).read_bytes()
        if sha256_bytes(content) != manifest_sha256:
            raise _changed()
        return ArtifactManifest.model_validate_json(content)
    except (OSError, ValidationError) as err:
        raise _changed() from err


def read_member_manifest(artifact_dir: Path, member: ArtifactMember) -> ArtifactManifest:
    """`read_listed_manifest` for a member of `artifact_dir`, against the hash its parent lists."""
    return read_listed_manifest(artifact_dir / MEMBERS_DIR / member.name, member.manifest_sha256)


def _failed(error: BaseException) -> SubledgerError:
    """A new error with a fixed message: the old one may hold row text."""
    code = error.code if isinstance(error, SubledgerError) else ErrorCode.E_VALIDATION
    return SubledgerError(
        code,
        "A predictor of an installed package failed.",
        "Fix or remove the installed package that adds this predictor.",
    )


def _share(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and 0 <= value <= 1


def _wrong(output: Mapping[str, JsonValue]) -> bool:
    """True for a label that is not text, or a confidence that is not between 0 and 1."""
    confidences = output.get("confidences", [])
    return (
        not isinstance(output.get("label", ""), str)
        or not _share(output.get("confidence", 0))
        or not isinstance(confidences, list)
        or not all(map(_share, confidences))
    )


class _GuardedPredictor:
    """A predictor that does not ship with Subledger. Nothing it raises reaches a caller, and it
    gets a copy of the input."""

    def __init__(self, point: EntryPoint, artifact_dir: Path, manifest: ArtifactManifest) -> None:
        self.manifest = manifest
        try:
            self._inner: Predictor = point.load()(artifact_dir, manifest)
        except (Exception, SystemExit) as err:  # noqa: BLE001 - its message may hold row text
            raise _failed(err) from None

    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]:
        try:
            found = self._inner.predict(deepcopy([dict(row) for row in inputs]))
            # plain JSON values only: no subclass of the package's own goes on
            outputs: list[dict[str, JsonValue]] = json.loads(canonical_json([*found]))
            if len(outputs) != len(inputs) or any(map(_wrong, outputs)):
                raise ValueError
        except (Exception, SystemExit) as err:  # noqa: BLE001 - its message may hold row text
            raise _failed(err) from None
        return outputs


def load_predictor(artifact_dir: Path, checked: ArtifactManifest | None = None) -> Predictor:
    """Run `verify_manifest`, then load the predictor the manifest names.

    `checked` is a manifest that the caller has judged. A directory that no longer holds it is
    refused before anything is imported (SPEC-007 section 1.2b).
    """
    manifest = verify_manifest(artifact_dir)
    if checked is not None and manifest != checked:
        raise _changed()
    known = sorted(point.name for point in installed(PREDICTOR_GROUP)[0])
    point = _entry(PREDICTOR_GROUP, manifest.predictor, "predictor", known)
    if not point.value.startswith("subledger."):
        return _GuardedPredictor(point, artifact_dir, manifest)
    with _installed("predictor"):
        loader: Callable[[Path, ArtifactManifest], Predictor] = point.load()
    return loader(artifact_dir, manifest)
