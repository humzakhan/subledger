"""Frozen local embedding neighbours of one replay window (SPEC-016 1.10, REQ-016-35).

The pinned `qwen3-embedding-0.6b` files are hash-checked and loaded offline by the same
`Encoder` as the `embedding_head` method. Nothing is downloaded or fitted. Texts are data and
stay in memory: the cache keys them by hash and nothing is written.
"""

import hashlib
import importlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, Protocol

from subledger.backends.torch_common.device import limit_vram, make_deterministic
from subledger.backends.torch_common.embedding import Encoder
from subledger.backends.torch_common.ml import Dynamic
from subledger.core import ErrorCode, SubledgerError, sha256_file
from subledger.registry.loader import load_registry
from subledger.replay.diagnostic_types import DiagnosticInputs, Neighbour

__all__ = ["EmbeddingCache", "build_neighbours"]

_MODEL_ID: Final = "qwen3-embedding-0.6b"
_CHUNK: Final = 256  # test rows per similarity product


class _Embeds(Protocol):
    def embed(self, texts: Sequence[str], *, max_length: int, batch_size: int) -> Dynamic: ...


@dataclass(slots=True)
class EmbeddingCache:
    """One loaded model and the vectors it gave, shared by the windows of one run."""

    encoder: _Embeds | None = None
    settings: tuple[Path, str, int] | None = None  # of the stored vectors
    vectors: dict[bytes, Dynamic] = field(default_factory=dict[bytes, Dynamic])


def _invalid(message: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, message)


def _verify(directory: Path) -> None:
    """Every pinned file has its listed SHA-256 and no other file is there."""
    listed = load_registry().resolve_for_job(_MODEL_ID).file_sha256
    present = {
        path.relative_to(directory).as_posix() for path in directory.rglob("*") if not path.is_dir()
    }
    if (
        not listed
        or present != set(listed)
        or any(sha256_file(directory / name) != digest for name, digest in listed.items())
    ):
        message = f"The local files of {_MODEL_ID} do not match the registry."
        raise SubledgerError(ErrorCode.E_CHECK_FAILED, message)


def _load(directory: Path, device: str) -> _Embeds:
    _verify(directory)
    try:
        make_deterministic(device)
        if device == "cuda":
            limit_vram()
        return Encoder(directory, device)
    except SubledgerError:
        raise
    except Exception:  # noqa: BLE001 - a library message may hold a local path
        message = "The local embedding model could not be loaded."
        raise SubledgerError(ErrorCode.E_BACKEND_UNAVAILABLE, message) from None


def _key(text: str) -> bytes:
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).digest()


def _fill(  # noqa: PLR0913 - the inference options of one run
    cache: EmbeddingCache,
    texts: Sequence[str],
    model_path: Path,
    *,
    device: str,
    max_length: int,
    batch_size: int,
) -> None:
    """Embed each text that the cache lacks, once, in an order that the input does not change."""
    missing = sorted(
        {text for text in texts if _key(text) not in cache.vectors},
        key=lambda text: (len(text), text),
    )
    if not missing:
        return
    if cache.encoder is None:
        cache.encoder = _load(model_path, device)
    numpy = importlib.import_module("numpy")
    try:
        found = numpy.asarray(
            cache.encoder.embed(missing, max_length=max_length, batch_size=batch_size),
            dtype=numpy.float32,
        )
    except Exception:  # noqa: BLE001 - its message may hold row text
        message = "Local embedding inference failed."
        raise SubledgerError(ErrorCode.E_INTERNAL, message) from None
    if found.ndim != 2 or len(found) != len(missing) or not numpy.isfinite(found).all():  # noqa: PLR2004 - rows by dimension
        raise SubledgerError(ErrorCode.E_CHECK_FAILED, "The model gave unusable vectors.")
    for text, vector in zip(missing, found, strict=True):
        cache.vectors[_key(text)] = vector.copy()


def build_neighbours(  # noqa: PLR0913 - the inference options of one run
    inputs: DiagnosticInputs,
    model_path: Path,
    *,
    top_k: int = 5,
    device: str = "cpu",
    max_length: int = 256,
    batch_size: int = 8,
    cache: EmbeddingCache | None = None,
) -> Mapping[str, tuple[Neighbour, ...]]:
    """The nearest earlier rows of each test row of one window, best first, by cosine.

    A tie goes to the lower row ID. A window with no history gives empty lists.
    """
    history = sorted(inputs.history, key=lambda row: row.row_id)
    ids = [row.row_id for row in history]
    tested = [row.row_id for row in inputs.evaluation]
    if len(set(ids)) != len(ids) or len(set(tested)) != len(tested) or set(ids) & set(tested):
        raise _invalid("History and test row ids must be unique and apart.")
    if top_k < 1:
        raise _invalid("top_k must be at least 1.")
    if not history or not tested:
        return dict.fromkeys(tested, ())
    used = EmbeddingCache() if cache is None else cache
    settings = (model_path, device, max_length)
    if used.settings not in (None, settings):
        raise _invalid("One cache serves one model, device and max_length.")
    used.settings = settings
    _fill(
        used,
        [row.text for row in (*history, *inputs.evaluation)],
        model_path,
        device=device,
        max_length=max_length,
        batch_size=batch_size,
    )
    numpy = importlib.import_module("numpy")
    # One column per distinct text, so that equal texts tie exactly.
    distinct = list(dict.fromkeys(_key(row.text) for row in history))
    place = {key: index for index, key in enumerate(distinct)}
    columns = numpy.array([place[_key(row.text)] for row in history])
    earlier = numpy.stack([used.vectors[key] for key in distinct])
    found: dict[str, tuple[Neighbour, ...]] = {}
    for start in range(0, len(inputs.evaluation), _CHUNK):
        rows = inputs.evaluation[start : start + _CHUNK]
        queries = numpy.stack([used.vectors[_key(row.text)] for row in rows])
        similarity = numpy.clip(queries @ earlier.T, -1.0, 1.0)
        for row, line in zip(rows, similarity, strict=True):
            scores = line[columns]
            nearest = numpy.argsort(-scores, kind="stable")[:top_k]
            found[row.row_id] = tuple(Neighbour(ids[int(i)], float(scores[i])) for i in nearest)
    return found
