"""Copy a preset into a project (REQ-014-04). The preset itself is only read."""

from pathlib import Path

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.presets.loader import Preset
from subledger.taskspec.files import read_task_bytes, write_task_bytes

__all__ = ["install_preset"]


def install_preset(preset: Preset, project_root: Path, *, store: Path | None = None) -> Path:
    """Copy `task.yaml` and `context/` to `tasks/<id>/` and return the new `task.yaml`.

    A file that exists with other content is not overwritten: `E_VALIDATION`, and nothing
    is written. `store` is the project's protected store: an agent session refuses a task file
    that leads there or out of the project (REQ-001-37).
    """
    target = project_root / "tasks" / preset.manifest.id
    sources = [preset.folder / preset.manifest.task_spec]
    sources += sorted(path for path in (preset.folder / "context").rglob("*") if path.is_file())
    files = [(target / path.relative_to(preset.folder), path.read_bytes()) for path in sources]
    missing: list[tuple[Path, bytes]] = []
    for path, data in files:  # every file is read before the first one is written
        if not path.is_dir():
            found = read_task_bytes(path, root=project_root, store=store)
            if found is None:
                missing.append((path, data))
            if found is None or found == data:
                continue
        message = "The project has another file for this task. Install does not overwrite it."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    for path, data in missing:
        write_task_bytes(path, data, root=project_root, store=store)
    return target / preset.manifest.task_spec
