"""Operations on projects."""

from pydantic import BaseModel

from subledger.api.models import ProjectInfo, ProjectInitRequest
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.money import parse_usd_micro
from subledger.core.operation import OpResult
from subledger.storage.project import Project
from subledger.storage.records import ProtectedControls

__all__ = ["init_project"]


def init_project(request: ProjectInitRequest) -> OpResult[BaseModel]:
    """`project.init`: returns `ProjectInfo`."""
    values: dict[str, int] = {}
    if request.budget_usd is not None:
        values["budget_total_micro_usd"] = parse_usd_micro(request.budget_usd)
    if request.eval_quota is not None:
        values["holdout_eval_quota"] = request.eval_quota
    if request.min_cell_size is not None:
        values["min_cell_size"] = request.min_cell_size
    if any(value < 0 for value in values.values()):
        message = "A budget, quota or cell size must not be negative."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    name = request.name or request.path.resolve().name
    project = Project.init(request.path, name, controls=ProtectedControls(**values))
    config = project.config
    return OpResult[BaseModel](
        data=ProjectInfo(
            project_id=config.project_id,
            name=config.name,
            path=str(project.root),
            schema_version=config.schema_version,
            created_at=config.created_at,
            default_privacy_class=config.default_privacy_class,
        )
    )
