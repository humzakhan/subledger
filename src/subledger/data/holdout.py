"""The staged, resumable `data carve` (SPEC-006 section 1.6)."""

from collections.abc import Callable, Mapping
from typing import Literal

from subledger.core.operation import OpResult
from subledger.data.models import CarveRequest, ImportResult
from subledger.storage.project import Project

__all__ = ["CarveStep", "carve"]

# Reported to `checkpoint` after each step, so a test can stop a carve there.
CarveStep = Literal["recorded", "staged", "sealed", "deleted", "moved"]


def carve(
    project: Project,
    request: CarveRequest,
    *,
    scorer_hash: str,
    environ: Mapping[str, str] | None = None,
    checkpoint: Callable[[CarveStep], None] | None = None,
) -> OpResult[ImportResult]:
    """Split the first file of a task, seal the source and lock the holdout.

    `scorer_hash` is the fingerprint that the lock freezes. `environ` defaults to the process
    environment and is read for `SUBLEDGER_AGENT`.
    """
    raise NotImplementedError
