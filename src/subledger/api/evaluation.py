"""Operations on evaluations."""

from pydantic import BaseModel

from subledger.api.models import EvalRunRequest
from subledger.core.operation import OpResult

__all__ = ["run_eval"]


def run_eval(request: EvalRunRequest) -> OpResult[BaseModel]:
    """`eval.run`: returns `Report`, or `ReportRef` for `local_only`."""
    raise NotImplementedError
