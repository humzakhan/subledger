"""`preset.yaml` (SPEC-014 section 1.1) and the repeat-run tolerance of a task."""

from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from subledger.shapes.enums import Shape

__all__ = [
    "DEFAULT_METRIC_TOLERANCE_BP",
    "PresetManifest",
    "StarterModel",
    "metric_tolerance_bp",
]

DEFAULT_METRIC_TOLERANCE_BP: Final = 100  # a custom task has no recipe (REQ-014-18)

_STRICT = ConfigDict(extra="forbid", frozen=True)


class StarterModel(BaseModel):
    model_config = _STRICT

    pack: str  # path inside the preset
    trained_on: Literal["synthetic", "public"]
    evidence: Literal["smoke"]  # never "real": only the user's own holdout gives that


class PresetManifest(BaseModel):
    model_config = _STRICT

    preset_version: Literal[1]
    id: str = Field(pattern=r"^[a-z][a-z0-9-]{1,62}$")  # also the task name
    title: str = Field(min_length=1)
    shape: Shape
    task_spec: Literal["task.yaml"]
    starter_model: StarterModel | None
    importers: list[str]
    review_layout: str
    min_app_version: str
    # Basis points of the primary metric that a repeat run may differ by.
    metric_tolerance_bp: StrictInt = Field(ge=0, le=10_000)


def metric_tolerance_bp(manifest: PresetManifest | None) -> int:
    """The tolerance of a recipe, or the default for a custom task (`manifest` is None)."""
    return DEFAULT_METRIC_TOLERANCE_BP if manifest is None else manifest.metric_tolerance_bp
