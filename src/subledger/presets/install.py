"""Copy a preset into a project (REQ-014-04). The preset itself is only read."""

from pathlib import Path

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.fsio import atomic_write_bytes
from subledger.presets.loader import Preset

__all__ = ["install_preset"]


def install_preset(preset: Preset, project_root: Path) -> Path:
    """Copy `task.yaml` and `context/` to `tasks/<id>/` and return the new `task.yaml`.

    A file that exists with other content is not overwritten: `E_VALIDATION`, and nothing
    is written.
    """
    target = project_root / "tasks" / preset.manifest.id
    sources = [preset.folder / preset.manifest.task_spec]
    sources += sorted(path for path in (preset.folder / "context").rglob("*") if path.is_file())
    files = [(target / path.relative_to(preset.folder), path.read_bytes()) for path in sources]
    for path, data in files:
        if path.exists() and (not path.is_file() or path.read_bytes() != data):
            message = "The project has another file for this task. Install does not overwrite it."
            raise SubledgerError(ErrorCode.E_VALIDATION, message)
    for path, data in files:
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            atomic_write_bytes(path, data)
    return target / preset.manifest.task_spec
