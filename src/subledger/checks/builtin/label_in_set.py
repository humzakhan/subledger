"""`label_in_set`: the label is one of the classes, matched exactly (REQ-005-09)."""

from typing import ClassVar

from pydantic import BaseModel, ConfigDict

from subledger.checks.base import CheckContext, CheckResult, Target, failed, passed
from subledger.taskspec.models import TaskSpec

__all__ = ["LabelInSet", "LabelInSetParams"]


class LabelInSetParams(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    field: str | None = None  # default: the Classify `label_field`
    values: list[str] | None = None  # default: `shape_config.labels`


class LabelInSet:
    name: ClassVar[str] = "label_in_set"
    targets: ClassVar[frozenset[Target]] = frozenset(Target)
    ParamsModel: ClassVar[type[BaseModel]] = LabelInSetParams

    @classmethod
    def covers(cls, params: BaseModel, task: TaskSpec) -> frozenset[str]:
        field = LabelInSetParams.model_validate(params).field
        field = field or task.shape_config.get("label_field")
        return frozenset([field]) if isinstance(field, str) else frozenset()

    @classmethod
    def required_tables(cls, params: BaseModel) -> frozenset[str]:
        return frozenset()

    def run(self, ctx: CheckContext) -> CheckResult:
        params = LabelInSetParams.model_validate(ctx.params)
        field = params.field or ctx.task.shape_config.get("label_field")
        labels = ctx.task.shape_config.get("labels") if params.values is None else params.values
        if not isinstance(field, str) or not isinstance(labels, list):
            msg = "label_in_set needs a field and a list of labels"
            raise ValueError(msg)  # the runner turns this into `check_error`
        if field not in ctx.value:
            return failed(self.name, ctx, "label_missing", f"/{field}")
        value = ctx.value[field]
        if not isinstance(value, str) or value not in labels:
            return failed(self.name, ctx, "label_not_in_set", f"/{field}")
        return passed(self.name, ctx)
