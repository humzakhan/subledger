"""A Metal out-of-memory error ends a job as `insufficient_vram`, as on CUDA.

The shared worker ends a job that way, and removes its files, on torch's `OutOfMemoryError`. MLX
and MPS raise a `RuntimeError` that only its message tells apart, so a method is wrapped to raise
the torch class instead. A failure that kills the process still ends as `worker_died`.
"""

import contextlib
import dataclasses
import functools
from collections.abc import Generator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from subledger.backends.torch_common.method import Classifier, Method, ModelConfig, TrainJob
from subledger.backends.torch_common.ml import load_ml
from subledger.backends.torch_common.weights import Weights
from subledger.core import JsonValue

__all__ = ["report_out_of_memory"]

# In lower case. The first two are MLX's allocator, the next is Metal's text for a command buffer
# that did not fit (`kIOGPUCommandBufferCallbackErrorOutOfMemory`), the last is torch on MPS.
_MESSAGES: Final = (
    "[malloc] unable to allocate",
    "[metal::malloc]",
    "insufficient memory",
    "mps backend out of memory",
)


@contextlib.contextmanager
def _metal_memory() -> Generator[None]:
    try:
        yield
    except (MemoryError, RuntimeError) as err:
        text = str(err).lower()
        if isinstance(err, MemoryError) or any(message in text for message in _MESSAGES):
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
