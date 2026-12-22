"""Operations on runs (SPEC-013 section 1.5)."""

from pydantic import BaseModel

from subledger.api.models import RunStartRequest
from subledger.core.operation import OpResult

__all__ = ["start_run"]


def start_run(request: RunStartRequest) -> OpResult[BaseModel]:
    """`run.start`: returns `RunStartResult`."""
    raise NotImplementedError
