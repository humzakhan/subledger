"""Operations on datasets."""

from pathlib import Path

import yaml
from pydantic import BaseModel, ValidationError

from subledger.api.context import load_task, open_project, redacted
from subledger.api.models import DataCarveRequest
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.operation import OpResult
from subledger.data.holdout import carve
from subledger.data.models import CarveRequest, ImportMapping
from subledger.scoring.report import scorer_hash

__all__ = ["carve_data"]


def _mapping(path: Path) -> ImportMapping:
    try:
        return ImportMapping.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError):
        message = "The mapping file could not be read as a mapping."
        raise SubledgerError(ErrorCode.E_VALIDATION, message) from None


def carve_data(request: DataCarveRequest) -> OpResult[BaseModel]:
    """`data.carve`: returns `ImportResult` (SPEC-006)."""
    if request.file is None and not request.resume:
        message = "Give the source FILE, or --resume to continue a pending carve."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    project = open_project(request.project)
    spec = load_task(project, request.task)
    result = carve(
        project,
        CarveRequest(
            task=spec.name,
            file=request.file or Path(),  # ignored with `resume`
            provenance=request.provenance,
            mapping=None if request.mapping_file is None else _mapping(request.mapping_file),
            resume=request.resume,
        ),
        scorer_hash=scorer_hash(),
    )
    return OpResult[BaseModel](
        data=result.data,
        warnings=redacted(result.warnings, spec.privacy.privacy_class.value),
    )
