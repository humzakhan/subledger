"""Operations on models."""

from pydantic import BaseModel

from subledger.api.models import ModelPromoteRequest
from subledger.core.operation import OpResult

__all__ = ["promote_model"]


def promote_model(request: ModelPromoteRequest) -> OpResult[BaseModel]:
    """`model.promote`: M0 refuses (SPEC-007)."""
    raise NotImplementedError
