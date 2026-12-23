"""`schema_valid`: the value validates against `output_schema` (REQ-005-08)."""

from collections.abc import Sequence
from typing import ClassVar

from jsonschema import Draft202012Validator, FormatChecker
from pydantic import BaseModel

from subledger.checks.base import CheckContext, CheckResult, NoParams, Target, failed, passed
from subledger.taskspec.models import TaskSpec
from subledger.taskspec.schemas import strict_validator

__all__ = ["SchemaValid"]


def _pointer(path: Sequence[object]) -> str:
    return "".join(f"/{str(part).replace('~', '~0').replace('/', '~1')}" for part in path)


class SchemaValid:
    name: ClassVar[str] = "schema_valid"
    targets: ClassVar[frozenset[Target]] = frozenset(Target)
    ParamsModel: ClassVar[type[BaseModel]] = NoParams

    def __init__(self) -> None:
        self._built: tuple[TaskSpec, Draft202012Validator] | None = None

    def _validator(self, task: TaskSpec) -> Draft202012Validator:
        """The validator of `task`, built once for all the rows of a run."""
        if self._built is None or self._built[0] is not task:
            strict = strict_validator(task.output_schema)  # a float is never an integer
            validator = type(strict)(task.output_schema, format_checker=FormatChecker())
            self._built = (task, validator)
        return self._built[1]

    @classmethod
    def covers(cls, params: BaseModel, task: TaskSpec) -> frozenset[str]:
        """Nothing: a type check does not make a value right, so it is not coverage."""
        return frozenset()

    @classmethod
    def required_tables(cls, params: BaseModel) -> frozenset[str]:
        return frozenset()

    def run(self, ctx: CheckContext) -> CheckResult:
        validator = self._validator(ctx.task)
        pointers: list[str] = []
        for error in validator.iter_errors(ctx.value):  # pyright: ignore[reportUnknownMemberType] - jsonschema stubs leave the argument untyped
            path: list[object] = list(error.absolute_path)
            required, instance = error.validator_value, error.instance
            if (
                error.validator == "required"
                and isinstance(required, list)
                and isinstance(instance, dict)
            ):
                path += [name for name in required if name not in instance][:1]  # pyright: ignore[reportUnknownVariableType] - untyped jsonschema data
            pointers.append(_pointer(path))
        if not pointers:
            return passed(self.name, ctx)
        return failed(self.name, ctx, "schema_invalid", min(pointers))
