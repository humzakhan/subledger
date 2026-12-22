"""The `local-cpu` backend: trains in the calling process (SPEC-009 1.4, ADR-015).

Params (all strings unless noted): `text_fields` (comma-separated), `label_field`, `labels_json`,
`payee_field`, `max_accepted_error`; for `tfidf_logreg` also the ints `n_features_log2`,
`ngram_max`, `c_milli` and `max_iter`.

Call order: `submit` (trains, terminal on return), `status`, then `fetch_artifacts` on the same
backend instance. A failed job reports `failed` with the exception class as `message`.
"""

from pathlib import Path
from typing import Final

from subledger.backends.base import (
    ArtifactManifest,
    Capabilities,
    CostEstimate,
    JobHandle,
    JobSpec,
    JobStatus,
    LogChunk,
)

__all__ = ["BACKEND_NAME", "METHODS", "LocalCpuBackend"]

BACKEND_NAME: Final = "local-cpu"
METHODS: Final = ("majority", "keyword_rules", "payee_lookup", "tfidf_logreg")


class LocalCpuBackend:
    def __init__(self, project_root: Path) -> None:
        self._root = project_root

    def capabilities(self) -> Capabilities:
        raise NotImplementedError

    def estimate(self, job: JobSpec) -> CostEstimate:
        raise NotImplementedError

    def submit(self, job: JobSpec) -> JobHandle:
        raise NotImplementedError

    def status(self, handle: JobHandle) -> JobStatus:
        raise NotImplementedError

    def logs(self, handle: JobHandle, offset: int = 0) -> LogChunk:
        raise NotImplementedError

    def cancel(self, handle: JobHandle) -> None:
        raise NotImplementedError

    def fetch_artifacts(self, handle: JobHandle, dest: Path) -> ArtifactManifest:
        raise NotImplementedError
