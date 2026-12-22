"""Operations on predictions (SPEC-013 section 1.7)."""

from pydantic import BaseModel

from subledger.api.models import PredictRunRequest
from subledger.core.operation import OpResult

__all__ = ["run_predict"]


def run_predict(request: PredictRunRequest) -> OpResult[BaseModel]:
    """`predict.run`: `PredictSummary` for `local_only`, else `PredictResult`."""
    raise NotImplementedError
