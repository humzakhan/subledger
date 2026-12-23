"""Presets: `preset list`, the first step of the recipe intake (SPEC-013 section 1.11)."""

from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from subledger.api.features.common import Feature, Operation, command, operation, tool
from subledger.api.models import CommandSpec
from subledger.core.operation import OpResult
from subledger.hardware.detect import detect_hardware
from subledger.presets.listing import PresetList, list_presets
from subledger.presets.loader import load_presets
from subledger.registry.loader import load_registry

__all__ = ["FEATURE"]


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    project: Path | None = None  # every command takes it; nothing here belongs to a project


def _list_presets(_request: _Request) -> OpResult[BaseModel]:
    return OpResult(data=list_presets(load_presets(), load_registry(), detect_hardware()))


def _operations(_commands: Sequence[CommandSpec]) -> tuple[tuple[str, Operation], ...]:
    return (operation("preset.list", _Request, PresetList, _list_presets),)


FEATURE = Feature(
    operations=_operations,
    commands=(
        command(
            "preset list",
            "preset.list",
            "List the recipes, with the models this machine can train for each and why it cannot "
            "train the others, and the offer of a custom recipe. Run it first: ask the user which "
            "recipe to run. Reads no project data.",
            "preset-list",
        ),
    ),
    tools=(
        tool(
            "preset_list",
            "preset.list",
            "preset list",
            "{project?}",
            "PresetList object",
            "List the recipes and what this machine can train for each. Ask the user which "
            "recipe to run, or offer the custom recipe.",
            milestone="M1",
        ),
    ),
)
