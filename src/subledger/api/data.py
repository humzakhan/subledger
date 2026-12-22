"""Operations on datasets."""

from pydantic import BaseModel

from subledger.api.models import DataCarveRequest
from subledger.core.operation import OpResult

__all__ = ["carve_data"]


def carve_data(request: DataCarveRequest) -> OpResult[BaseModel]:
    """`data.carve`: returns `ImportResult` (SPEC-006)."""
    raise NotImplementedError
