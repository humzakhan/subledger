"""Frozen descriptor models for a shape, its ladder and its recipe (SPEC-004 section 1.1)."""

from collections.abc import Callable
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue

from subledger.shapes.enums import RungKind, Shape

__all__ = [
    "ConfigIssue",
    "ConfigValidator",
    "RecipeDescriptor",
    "RungDescriptor",
    "ShapeDescriptor",
]


class RungDescriptor(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    order: int  # 0-based, strictly increasing within a shape
    kind: RungKind
    model_ref: str | None  # registry id (SPEC-010); None for rules and templates
    min_milestone: str  # "M0".."M7" or "later"; a planning estimate


class RecipeDescriptor(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    recipe_id: str
    data_build: str
    training_methods: list[str]
    backends: list[str]
    production_form_rule: str


class ConfigIssue(BaseModel):
    """One problem in a `shape_config`. `path` is a JSON pointer inside `shape_config`."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    path: str
    code: str
    message: str


# (shape_config, input_schema, output_schema) -> issues; [] means valid.
type ConfigValidator = Callable[
    [dict[str, JsonValue], dict[str, JsonValue], dict[str, JsonValue]], list[ConfigIssue]
]


class ShapeDescriptor(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    shape: Shape
    title: str
    allowed_metrics: list[str]
    default_primary: str
    evidence_kind: Literal["deterministic", "judged"]
    implemented_in: str  # "M0" for Classify
    scoring_contract: str
    ladder: list[RungDescriptor]
    recipe: RecipeDescriptor | None
    validate_config: ConfigValidator = Field(exclude=True)  # callable, not serialised
