"""Operations on models.

Warnings are redacted by the strictest of the classes of the task, the run and its chain.
"""

from pathlib import Path

from pydantic import BaseModel, ConfigDict

from subledger.api.context import load_task, open_project, redacted, require_normal_run
from subledger.api.models import ModelPromoteRequest
from subledger.core.operation import OpResult
from subledger.core.privacy import PrivacyClass, run_policy
from subledger.scoring.models import ScoringFailure
from subledger.scoring.promote import champion, promote
from subledger.storage.runs import RunStore

__all__ = ["ModelChampionRequest", "promote_model", "show_champion"]


class ModelChampionRequest(BaseModel):
    """`model.champion` input."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    task: str
    project: Path | None = None


def promote_model(request: ModelPromoteRequest) -> OpResult[BaseModel]:
    """`model.promote`: a person confirms at the terminal (SPEC-007 section 1.6)."""
    project = open_project(request.project)
    spec = load_task(project, request.task)
    frozen = project.protected().holdout_state(spec.name).frozen
    require_normal_run(RunStore(project).get(request.run))
    try:
        champion = promote(project, spec.name, request.run)
    except ScoringFailure as failure:  # `promote` found the run before it could fail this way
        record = RunStore(project).get(request.run)
        now = run_policy(spec.privacy, record.config, record.run_dir).privacy_class
        carved = None if frozen is None else frozen.privacy_class
        if carved != "local_only" and now is not PrivacyClass.LOCAL_ONLY:
            raise
        raise ScoringFailure(
            failure.errors,
            None,
            failure.run_id,
            redacted(failure.warnings, PrivacyClass.LOCAL_ONLY),
        ) from None
    return OpResult[BaseModel](data=champion, run_id=request.run)


def show_champion(request: ModelChampionRequest) -> OpResult[BaseModel]:
    """`model.champion`: the champion row of a task, else `E_CHAMPION_NOT_FOUND`."""
    project = open_project(request.project)
    spec = load_task(project, request.task)
    current = champion(project, spec.name)
    return OpResult[BaseModel](data=current, run_id=current.run_id)
