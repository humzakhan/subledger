"""Operations on models."""

from pydantic import BaseModel

from subledger.api.context import load_task, open_project
from subledger.api.models import ModelPromoteRequest
from subledger.core.errors import OpFailure
from subledger.core.operation import OpResult
from subledger.scoring.promote import promote

__all__ = ["promote_model"]


def promote_model(request: ModelPromoteRequest) -> OpResult[BaseModel]:
    """`model.promote`: M0 refuses (SPEC-007)."""
    project = open_project(request.project)
    spec = load_task(project, request.task)
    try:
        champion = promote(project, spec.name, request.run)
    except OpFailure as failure:
        if spec.privacy.privacy_class.value != "local_only":
            raise
        raise OpFailure(failure.errors, None, failure.run_id) from None
    return OpResult[BaseModel](data=champion, run_id=request.run)
