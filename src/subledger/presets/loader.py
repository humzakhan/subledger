"""Read the preset packages under `presets/` of the repository."""

from dataclasses import dataclass
from pathlib import Path
from typing import Final

import yaml

from subledger.checks.runner import validate_check_refs
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.presets.manifest import PresetManifest
from subledger.taskspec.loader import load_task_file
from subledger.taskspec.models import TaskSpec
from subledger.taskspec.yamlread import read_yaml

__all__ = ["PRESETS_ROOT", "Preset", "load_presets"]

# `src/subledger/presets/loader.py` is three directories below the repository root.
PRESETS_ROOT: Final = Path(__file__).resolve().parents[3] / "presets"


@dataclass(frozen=True, slots=True)
class Preset:
    folder: Path
    manifest: PresetManifest
    task: TaskSpec


def _invalid(message: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, message)


def _load(folder: Path) -> Preset:
    try:
        document, duplicates = read_yaml((folder / "preset.yaml").read_text(encoding="utf-8"))
        manifest = PresetManifest.model_validate(document)
    except (OSError, yaml.YAMLError, ValueError) as err:  # pydantic errors are ValueError
        raise _invalid(f"Preset {folder.name} has no readable preset.yaml.") from err
    task = load_task_file(folder / manifest.task_spec)
    consistent = manifest.id == folder.name == task.name and task.shape is manifest.shape
    if duplicates or not consistent or validate_check_refs(task):
        raise _invalid(f"Preset {folder.name} does not agree with its task.yaml.")
    return Preset(folder=folder, manifest=manifest, task=task)


def load_presets(root: Path = PRESETS_ROOT) -> list[Preset]:
    """Every preset, by id. Raises `E_VALIDATION` when `root` or a package is not valid."""
    if not root.is_dir():
        raise _invalid("The presets directory was not found. Run from a repository checkout.")
    return [_load(folder) for folder in sorted(root.iterdir()) if folder.is_dir()]
