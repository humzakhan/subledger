"""Operations on models."""

from pydantic import BaseModel

from subledger.api.context import load_task, open_project, redacted
from subledger.api.models import ModelPromoteRequest
from subledger.core.operation import OpResult
from subledger.scoring.models import ScoringFailure
from subledger.scoring.promote import promote

__all__ = ["promote_model"]


def promote_model(request: ModelPromoteRequest) -> OpResult[BaseModel]:
    """`model.promote`: M0 refuses (SPEC-007)."""
    project = open_project(request.project)
    spec = load_task(project, request.task)
    frozen = project.protected().holdout_state(spec.name).frozen
    privacy_class = spec.privacy.privacy_class.value if frozen is None else frozen.privacy_class
    try:
        champion = promote(project, spec.name, request.run)
    except ScoringFailure as failure:
        if privacy_class != "local_only":
            raise
        raise ScoringFailure(
            failure.errors,
            None,
            failure.run_id,
            redacted(failure.warnings, privacy_class),
        ) from None
    return OpResult[BaseModel](data=champion, run_id=request.run)
