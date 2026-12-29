"""The Pydantic models of `task.yaml` (SPEC-003 section 1.2)."""

from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    SerializerFunctionWrapHandler,
    StrictBool,
    StrictInt,
    StrictStr,
    model_serializer,
)

from subledger.core.privacy import PrivacyPolicy
from subledger.shapes.enums import Shape

__all__ = [
    "MAX_PARAMS",
    "CheckRef",
    "ContextSpec",
    "GateSpec",
    "IgnoredField",
    "LimitsSpec",
    "MetricSpec",
    "SplitSpec",
    "TaskSpec",
    "TeacherSpec",
]

MAX_PARAMS = 9_000_000_000

_STRICT = ConfigDict(extra="forbid", frozen=True)
# Accepts an int or a float, never a bool or a string.
_Number = Annotated[float, Field(strict=True)]


class CheckRef(BaseModel):
    model_config = _STRICT

    name: StrictStr = Field(pattern=r"^[a-z][a-z0-9_.]{1,62}$")
    target: Literal["label", "output"]
    params: dict[str, JsonValue] = Field(default_factory=dict)


class ContextSpec(BaseModel):
    model_config = _STRICT

    name: StrictStr
    kind: Literal["chart_of_accounts", "lookup_table", "tax_table"]
    source: StrictStr
    key_column: StrictStr


class IgnoredField(BaseModel):
    model_config = _STRICT

    field: StrictStr
    reason: StrictStr = Field(min_length=1)


class MetricSpec(BaseModel):
    model_config = _STRICT

    primary: StrictStr
    secondary: list[StrictStr] = Field(default_factory=list[str])
    scored_fields: list[StrictStr]
    ignore_fields: list[IgnoredField] = Field(default_factory=list[IgnoredField])


class GateSpec(BaseModel):
    """Relative to the best comparator, plus absolute floors (ADR-019)."""

    model_config = _STRICT

    floors: dict[StrictStr, _Number]
    baseline_margin: _Number = 0.0
    coverage: _Number = 0.5
    max_accepted_error: _Number
    min_holdout_rows: StrictInt
    min_units: StrictInt = 20


class SplitSpec(BaseModel):
    model_config = _STRICT

    method: Literal["time", "group", "random"] = "time"
    train: StrictInt = 0  # percents: all three, unless the two dates below are given
    dev: StrictInt = 0
    holdout: StrictInt = 0
    dev_from: StrictStr | None = None  # method time: the first day of dev and of the holdout
    holdout_from: StrictStr | None = None
    time_field: StrictStr | None = None
    group_by: list[StrictStr] = Field(default_factory=list[str])
    allow_random: StrictBool = False

    @model_serializer(mode="wrap")
    def _without_unset_dates(self, handler: SerializerFunctionWrapHandler) -> dict[str, object]:
        """A split by percent serialises as it did before dates existed, so its hash is stable."""
        dumped: dict[str, object] = handler(self)
        unset = {"dev_from", "holdout_from"} if self.dev_from is None else set[str]()
        return {name: value for name, value in dumped.items() if name not in unset}


class LimitsSpec(BaseModel):
    model_config = _STRICT

    max_params: StrictInt = MAX_PARAMS
    max_latency_ms: StrictInt | None = None
    max_memory_mb: StrictInt | None = None


class TeacherSpec(BaseModel):
    model_config = _STRICT

    kind: Literal["cloud", "local", "human"]
    name: StrictStr


class TaskSpec(BaseModel):
    model_config = _STRICT

    spec_version: Literal[1]
    name: StrictStr = Field(pattern=r"^[a-z][a-z0-9-]{1,62}$")
    version: StrictInt = Field(ge=1)
    shape: Shape
    plugin: StrictStr | None = None
    description: StrictStr = Field(min_length=1)  # Q-003-2
    shape_config: dict[str, JsonValue]
    input_schema: dict[str, JsonValue]  # holds the injected `$defs/money` after loading
    output_schema: dict[str, JsonValue]  # holds the injected `$defs/money` after loading
    context: list[ContextSpec] = Field(default_factory=list[ContextSpec])
    checks: list[CheckRef] = Field(default_factory=list[CheckRef])
    metric: MetricSpec
    gate: GateSpec
    split: SplitSpec
    limits: LimitsSpec = Field(default_factory=LimitsSpec)
    privacy: PrivacyPolicy = Field(default_factory=PrivacyPolicy)  # YAML: privacy: {class: ...}
    teacher: TeacherSpec | None = None
