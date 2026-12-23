"""The recipes, and which rungs of the ladder this machine can train (REQ-014-17).

Only the registry, the hardware profile and the shipped presets are read. No project data.
"""

from collections.abc import Sequence
from typing import Final

from pydantic import BaseModel, ConfigDict

from subledger.hardware.fit import fits
from subledger.hardware.profile import HardwareProfile
from subledger.presets.loader import Preset
from subledger.presets.manifest import DEFAULT_METRIC_TOLERANCE_BP
from subledger.registry.loader import Registry
from subledger.registry.models import ModelEntry, Quant
from subledger.shapes.descriptors import RungDescriptor
from subledger.shapes.enums import RungKind, Shape
from subledger.shapes.registry import require_implemented

__all__ = ["CustomRecipe", "PresetList", "PresetSummary", "RungStatus", "list_presets"]

_STRICT = ConfigDict(extra="forbid", frozen=True)
_BUILT: Final = ("M0", "M1")  # the rungs of a later milestone have no backend
_GPU_KINDS: Final = (RungKind.EMBEDDING_HEAD, RungKind.LORA)
_MLX_LORA: Final = ("qwen3.5-0.8b", "qwen3.5-2b")  # REQ-009-37
_QLORA_4BIT: Final = ("qwen3.5-4b",)  # trained as 4-bit QLoRA (REQ-009-34)


class RungStatus(BaseModel):
    model_config = _STRICT

    order: int
    kind: RungKind
    model_id: str | None  # None for rules and baselines, and for a family that is not built
    trainable: bool
    reason: str | None  # set exactly when not trainable


class PresetSummary(BaseModel):
    model_config = _STRICT

    id: str
    title: str
    shape: Shape
    description: str
    label_field: str
    labels: list[str]
    metric_tolerance_bp: int
    rungs: list[RungStatus]


class CustomRecipe(BaseModel):
    """The offer to describe a task that no recipe covers."""

    model_config = _STRICT

    shape: Shape
    description: str
    metric_tolerance_bp: int


class PresetList(BaseModel):
    model_config = _STRICT

    presets: list[PresetSummary]
    custom: CustomRecipe


def _blocked(rung: RungDescriptor, registry: Registry, profile: HardwareProfile) -> str | None:
    """Why this machine cannot train the rung, or None."""
    if rung.min_milestone not in _BUILT:
        return f"Not available: no backend trains this family before {rung.min_milestone}."
    if rung.model_ref is None:
        return None
    entry = registry.get(rung.model_ref)
    if not entry.verified:
        return "The model is not verified in the registry."
    return _gpu_blocked(rung.kind, entry, profile) if rung.kind in _GPU_KINDS else None


def _gpu_blocked(kind: RungKind, entry: ModelEntry, profile: HardwareProfile) -> str | None:
    if profile.accelerator == "cpu":
        return "Needs an NVIDIA GPU (CUDA) or Apple silicon (MLX)."
    if profile.accelerator == "mlx" and kind is RungKind.LORA and entry.id not in _MLX_LORA:
        return "MLX trains LoRA for Qwen3.5 0.8B and 2B only."
    if not profile.accelerator_ready:
        return f"Install the '{profile.accelerator}' extra."
    quant: Quant = "q4" if entry.id in _QLORA_4BIT else "fp16"
    need = fits(entry, quant, profile)
    if not need.fits:
        return (
            f"Needs {need.needed_mb} MB of memory with headroom; "
            f"this machine has {need.available_mb} MB."
        )
    return None


def _status(rung: RungDescriptor, registry: Registry, profile: HardwareProfile) -> RungStatus:
    reason = _blocked(rung, registry, profile)
    return RungStatus(
        order=rung.order,
        kind=rung.kind,
        model_id=rung.model_ref if rung.min_milestone in _BUILT else None,
        trainable=reason is None,
        reason=reason,
    )


def _summary(preset: Preset, registry: Registry, profile: HardwareProfile) -> PresetSummary:
    config = preset.task.shape_config
    labels = config["labels"]
    return PresetSummary.model_validate(
        {
            "id": preset.manifest.id,
            "title": preset.manifest.title,
            "shape": preset.manifest.shape,
            "description": preset.task.description,
            "label_field": config["label_field"],
            "labels": labels,
            "metric_tolerance_bp": preset.manifest.metric_tolerance_bp,
            "rungs": [
                _status(rung, registry, profile)
                for rung in require_implemented(preset.manifest.shape).ladder
            ],
        }
    )


def list_presets(
    presets: Sequence[Preset], registry: Registry, profile: HardwareProfile
) -> PresetList:
    """Every recipe with its rungs on this machine, and the custom recipe."""
    custom = CustomRecipe(
        shape=Shape.CLASSIFY,
        description=(
            "A Classify task you describe yourself: its input fields, its label field and "
            "its labels."
        ),
        metric_tolerance_bp=DEFAULT_METRIC_TOLERANCE_BP,
    )
    return PresetList(presets=[_summary(p, registry, profile) for p in presets], custom=custom)
