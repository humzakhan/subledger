"""`eval.run`: the only module that reads the locked holdout (SPEC-007 section 1.1)."""

from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

from subledger.core.operation import OpResult
from subledger.scoring.models import Report

if TYPE_CHECKING:
    from subledger.backends.base import Predictor
    from subledger.storage.project import Project

__all__ = ["eval_run"]


def eval_run(
    project: "Project",
    task: str,
    run_id: str,
    *,
    clock: Callable[[], datetime] | None = None,
    load: "Callable[[Path], Predictor] | None" = None,
) -> OpResult[Report]:
    """Score a run on the holdout and write `metrics.json`, `report.json` and `report.md`.

    A passed gate returns the report, with its warnings. A failed gate raises `ScoringFailure`
    with `E_GATE_FAILED`, the report as `data` and the same warnings. Other refusals raise
    `SubledgerError`.
    """
    raise NotImplementedError
