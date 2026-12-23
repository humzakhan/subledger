"""The shipped preset packages (SPEC-014 section 1.1)."""

import yaml

from subledger.checks.runner import validate_check_refs
from subledger.presets.loader import PRESETS_ROOT
from subledger.presets.manifest import PresetManifest
from subledger.taskspec.loader import load_task_file


def test_req_014_01_manifest_and_task_load() -> None:
    """REQ-014-01: each `preset.yaml` validates as `PresetManifest`, and its `task.yaml` loads
    and passes `validate_check_refs`."""
    folders = [path for path in PRESETS_ROOT.iterdir() if path.is_dir()]
    assert folders
    for folder in folders:
        text = (folder / "preset.yaml").read_text(encoding="utf-8")
        manifest = PresetManifest.model_validate(yaml.safe_load(text))
        assert manifest.id == folder.name
        spec = load_task_file(folder / manifest.task_spec)
        assert (spec.name, spec.shape) == (manifest.id, manifest.shape)
        assert validate_check_refs(spec) == []
