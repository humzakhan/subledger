"""A Metal out-of-memory error ends a job as `insufficient_vram`, as on CUDA.

The shared worker ends a job that way, and removes its files, on torch's `OutOfMemoryError`. MLX
and MPS raise a `RuntimeError` that only its message tells apart, so a method is wrapped to raise
the torch class instead. MLX can also abort the process, so nothing in it records why: then
the backend reads the Metal text in the worker log and ends the job the same way. A process
killed without that text still ends as `worker_died`.
"""

import contextlib
import dataclasses
import functools
from collections.abc import Generator, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from subledger.backends.base import MANIFEST_FILE
from subledger.backends.local_cpu import jobfiles
from subledger.backends.predictions import DEV_PREDICTIONS_FILE
from subledger.backends.torch_common.method import (
    CONFIG_FILE,
    Classifier,
    Method,
    ModelConfig,
    TrainJob,
)
from subledger.backends.torch_common.ml import load_ml
from subledger.backends.torch_common.weights import Weights
from subledger.core import JsonValue

__all__ = ["NO_VRAM", "end_killed_job", "report_out_of_memory"]

NO_VRAM: Final = "insufficient_vram"

# In lower case. The first two are MLX's allocator, the next is Metal's text for a command buffer
# that did not fit (`kIOGPUCommandBufferCallbackErrorOutOfMemory`), the last is torch on MPS.
_MESSAGES: Final = (
    "[malloc] unable to allocate",
    "[metal::malloc]",
    "insufficient memory",
    "mps backend out of memory",
)
# An abort writes its text last. Older text in the log is not why the worker died.
_LOG_TAIL_BYTES: Final = 64 * 1024


def _is_metal_text(text: str) -> bool:
    lowered = text.lower()
    return any(message in lowered for message in _MESSAGES)


def _log_tail(path: Path) -> str:
    with path.open("rb") as file:
        file.seek(max(path.stat().st_size - _LOG_TAIL_BYTES, 0))
        return file.read().decode("utf-8", errors="replace")


def end_killed_job(directory: Path, out_dir: Path, methods: Iterable[Method]) -> bool:
    """End the job of a dead worker as out of memory, if its log ends saying Metal ran out.

    Call it for a job that is `worker_died`. It removes the partial files, records how the job
    ended and returns True. A later job may use the same `out_dir`, so only files written no
    later than the last line of the dead worker's log are removed.
    """
    log = directory / jobfiles.WORKER_LOG_FILE
    if jobfiles.read_done(directory) is not None or not log.is_file():
        return False
    if not _is_metal_text(_log_tail(log)):
        return False
    died_ns = log.stat().st_mtime_ns
    names = {name for method in methods for name in method.files}
    for name in (*names, CONFIG_FILE, DEV_PREDICTIONS_FILE, MANIFEST_FILE):
        path = out_dir / name
        if path.is_file() and path.stat().st_mtime_ns <= died_ns:
            path.unlink(missing_ok=True)  # another `status` may be removing it too
    if out_dir.is_dir() and not any(out_dir.iterdir()):
        out_dir.rmdir()
    jobfiles.write_done(directory, jobfiles.Done(state="failed", message=NO_VRAM))
    return True


@contextlib.contextmanager
def _metal_memory() -> Generator[None]:
    try:
        yield
    except (MemoryError, RuntimeError) as err:
        if isinstance(err, MemoryError) or _is_metal_text(str(err)):
            raise load_ml("torch").OutOfMemoryError("Metal ran out of memory.") from err
        raise


@dataclass(frozen=True, slots=True)
class _Guarded:
    classifier: Classifier

    def classify(self, rows: Sequence[Mapping[str, JsonValue]]) -> list[tuple[str, float]]:
        with _metal_memory():
            return self.classifier.classify(rows)


def report_out_of_memory(method: Method) -> Method:
    """`method`, with training, loading and dev scoring guarded."""

    @functools.wraps(method.train)
    def train(job: TrainJob) -> dict[str, int]:
        with _metal_memory():
            return method.train(job)

    @functools.wraps(method.load)
    def load(artifact_dir: Path, config: ModelConfig, weights: Weights, device: str) -> Classifier:
        with _metal_memory():
            return _Guarded(method.load(artifact_dir, config, weights, device))

    return dataclasses.replace(method, train=train, load=load)
