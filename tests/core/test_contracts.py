"""REQ-007-46 and REQ-010-17: fields that later slices fill."""

import pytest
from pydantic import ValidationError

from subledger.backends.base import ArtifactManifest
from subledger.registry.models import ModelEntry
from subledger.scoring.models import Lineage

# Synthetic values: no model, dataset or machine.
_M0_MANIFEST: dict[str, object] = {
    "format_version": 1,
    "files": [],
    "base_model": "majority",
    "method": "majority",
    "adapter_format": "json",
    "predictor": "local-cpu",
    "label_field": "account",
    "labels": ["a"],
    "trained_on": {"dataset_hash": "ds_0", "n_train": 1, "n_dev": 1, "dev_correct": 1},
}
_M0_LINEAGE: dict[str, object] = {
    "task": "synthetic",
    "task_version": 1,
    "task_spec_hash": "ts_0",
    "dataset_hash": "ds_0",
    "recipe_id": "recipe",
    "backend": "local-cpu",
    "method": "majority",
    "artifact_manifest_sha256": "0" * 64,
}
_ENTRY: dict[str, object] = {
    "id": "synthetic-model",
    "family": "synthetic",
    "kind": "generative",
    "shapes": ["classify"],
    "source": "hf:example/synthetic",
    "revision": "0" * 40,
    "params_total": 1000,
    "params_active": None,
    "licence": "Apache-2.0",
    "licence_url": None,
    "memory_mb": {"q4": 1},
    "verified": True,
    "verified_on": "2026-01-01",
}


def test_req_007_46_environment_fields() -> None:
    """REQ-007-46: `Lineage` and `ArtifactManifest` MUST each have the fields `library_versions`
    (name to version), `gpu_name`, `driver_version` and `seeds` (name to integer), with empty or
    `None` defaults so that an M0 artifact still loads."""
    environment = {
        "library_versions": {"torch": "2.16"},
        "gpu_name": "synthetic-gpu",
        "driver_version": "1.0",
        "seeds": {"train": 7},
    }
    for model, m0 in ((ArtifactManifest, _M0_MANIFEST), (Lineage, _M0_LINEAGE)):
        old = model.model_validate(m0)
        assert (old.library_versions, old.gpu_name, old.driver_version, old.seeds) == (
            {},
            None,
            None,
            {},
        )
        new = model.model_validate({**m0, **environment})
        assert new.model_dump(include=set(environment)) == environment
        with pytest.raises(ValidationError):
            model.model_validate({**m0, "seeds": {"train": 7.0}})


def test_req_010_17_model_entry_file_hashes() -> None:
    """REQ-010-17: `ModelEntry` MUST have the field `file_sha256`, a map from a file path at the
    pinned revision to its SHA-256 (64 lowercase hex characters), empty by default, against which
    `model fetch` checks each file."""
    assert ModelEntry.model_validate(_ENTRY).file_sha256 == {}
    digest = "0123456789abcdef" * 4
    entry = ModelEntry.model_validate({**_ENTRY, "file_sha256": {"model.safetensors": digest}})
    assert entry.file_sha256 == {"model.safetensors": digest}
    for bad in (digest[:-1], digest + "0", digest.upper(), "g" * 64):
        with pytest.raises(ValidationError):
            ModelEntry.model_validate({**_ENTRY, "file_sha256": {"model.safetensors": bad}})
