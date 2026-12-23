"""The contract of a check (SPEC-005 section 1.1)."""

from collections.abc import Mapping
from enum import StrEnum
from typing import ClassVar, Protocol, Self

from pydantic import BaseModel, ConfigDict, model_validator

from subledger.core.types import JsonValue
from subledger.taskspec.models import TaskSpec

__all__ = [
    "Check",
    "CheckContext",
    "CheckResult",
    "CheckStatus",
    "ContextTable",
    "NoParams",
    "Target",
    "failed",
    "passed",
]

_FROZEN = ConfigDict(extra="forbid", frozen=True)


class Target(StrEnum):
    LABEL = "label"
    OUTPUT = "output"


class CheckStatus(StrEnum):
    PASS = "pass"  # noqa: S105 - a check status, not a password
    FAIL = "fail"


class CheckResult(BaseModel):
    """What one check said about one row. `detail` may hold row values and stays in core."""

    model_config = _FROZEN

    check: str
    target: Target
    status: CheckStatus
    code: str | None = None
    field: str | None = None  # a JSON pointer into the checked value
    detail: dict[str, JsonValue] | None = None

    @model_validator(mode="after")
    def _code_matches_status(self) -> Self:
        if (self.code is None) != (self.status is CheckStatus.PASS):
            msg = "code is set exactly when status is fail"
            raise ValueError(msg)
        return self

    def public(self) -> "CheckResult":
        """The copy every surface shows: no `detail` (REQ-005-19)."""
        return self.model_copy(update={"detail": None})


class ContextTable(BaseModel):
    model_config = _FROZEN

    name: str
    key_column: str
    keys: frozenset[str]


class CheckContext(BaseModel):
    model_config = _FROZEN

    target: Target
    input: dict[str, JsonValue]
    value: dict[str, JsonValue]  # the label or the model output being checked
    task: TaskSpec
    tables: Mapping[str, ContextTable]
    params: BaseModel  # an instance of the check's `ParamsModel`


class NoParams(BaseModel):
    """The `ParamsModel` of a check that takes none."""

    model_config = _FROZEN


class Check(Protocol):
    name: ClassVar[str]
    targets: ClassVar[frozenset[Target]]
    ParamsModel: ClassVar[type[BaseModel]]

    @classmethod
    def covers(cls, params: BaseModel, task: TaskSpec) -> frozenset[str]:
        """The top-level output fields this check inspects."""
        ...

    @classmethod
    def required_tables(cls, params: BaseModel) -> frozenset[str]: ...

    def run(self, ctx: CheckContext) -> CheckResult: ...


def passed(name: str, ctx: CheckContext) -> CheckResult:
    return CheckResult(check=name, target=ctx.target, status=CheckStatus.PASS)


def failed(name: str, ctx: CheckContext, code: str, field: str | None = None) -> CheckResult:
    return CheckResult(
        check=name, target=ctx.target, status=CheckStatus.FAIL, code=code, field=field
    )
