"""The only source of weights: the fetched, hash-checked cache of the registry (REQ-009-35).

Nothing here downloads. `subledger model fetch` is the one operation that does (REQ-010-14).
"""

from dataclasses import dataclass
from pathlib import Path

from subledger.core import ErrorCode, SubledgerError, sha256_file
from subledger.registry.fetch import default_cache_dir, model_dir
from subledger.registry.loader import load_registry
from subledger.registry.models import ModelEntry

__all__ = ["ModelSource", "Weights"]


@dataclass(frozen=True, slots=True)
class Weights:
    """One model at its pinned revision, in the cache."""

    entry: ModelEntry
    directory: Path


@dataclass(frozen=True, slots=True)
class ModelSource:
    """Where weights come from. None means the packaged registry and the default cache."""

    registry_path: Path | None = None
    cache_dir: Path | None = None

    def entry(self, model_id: str) -> ModelEntry:
        """Return the verified registry entry. Raise `E_MODEL_UNKNOWN` or `E_MODEL_UNVERIFIED`."""
        return load_registry(self.registry_path).resolve_for_job(model_id)

    def present(self, entry: ModelEntry) -> Weights:
        """Every listed file exists. A quick check that reads no weights."""
        cache = default_cache_dir() if self.cache_dir is None else self.cache_dir
        directory = model_dir(entry, cache)
        if not entry.file_sha256 or not all(
            (directory / name).is_file() for name in entry.file_sha256
        ):
            raise SubledgerError(
                ErrorCode.E_BACKEND_UNAVAILABLE,
                f"The weights of {entry.id} are not in the model cache.",
                f"Run: subledger model fetch {entry.id}",
            )
        return Weights(entry, directory)

    def verified(self, entry: ModelEntry) -> Weights:
        """`present`, and every file has its listed SHA-256 and no other file is there.

        An unlisted file is refused because a model loader reads files by their name.
        """
        weights = self.present(entry)
        found = {
            path.relative_to(weights.directory).as_posix()
            for path in weights.directory.rglob("*")
            if not path.is_dir()
        }
        unlisted = found - set(entry.file_sha256)
        changed = [
            name
            for name, digest in sorted(entry.file_sha256.items())
            if sha256_file(weights.directory / name) != digest
        ]
        if unlisted or changed:
            raise SubledgerError(
                ErrorCode.E_CHECK_FAILED,
                f"The cached weights of {entry.id} do not match the registry.",
                f"Delete the model from the cache, then run: subledger model fetch {entry.id}",
            )
        return weights
