"""Operations on projects."""

from pydantic import BaseModel

from subledger.api.models import ProjectInitRequest
from subledger.core.operation import OpResult

__all__ = ["init_project"]


def init_project(request: ProjectInitRequest) -> OpResult[BaseModel]:
    """`project.init`: returns `ProjectInfo`."""
    raise NotImplementedError
