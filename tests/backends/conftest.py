"""A tiny project for backend tests. All data is the synthetic `testing.splits` fixture."""

import importlib.util
from dataclasses import dataclass
from pathlib import Path

import pytest

from subledger.backends import ArtifactManifest, JobHandle, JobSpec, load_backend
from subledger.backends.base import wait_for_job
from subledger.core import PrivacyClass, canonical_json, sha256_file
from subledger.testing.splits import write_split_pair

pytest.register_assert_rewrite("subledger.backends.conformance")

METHODS = ("majority", "keyword_rules", "payee_lookup", "tfidf_logreg")
# `utilities` is configured but absent from the train rows.
LABELS = ["meals", "office_supplies", "software", "travel", "utilities"]


@dataclass(frozen=True)
class Bench:
    root: Path

    def spec(self, method: str) -> JobSpec:
        inputs = self.root / "inputs"
        return JobSpec(
            schema_version=1,
            run_id="run_synthetic",
            task="classify-expense",
            task_version=1,
            task_spec_hash="ts_synthetic",
            privacy_class=PrivacyClass.LOCAL_ONLY,
            backend="local-cpu",
            base_model="none",
            method=method,
            params={
                "text_fields": "description",
                "label_field": "category",
                "labels_json": canonical_json(LABELS).decode(),
                "payee_field": "description",
                "max_accepted_error": "0.1",
            },
            dataset_hash="dh_synthetic",
            train_path="inputs/train.parquet",
            dev_path="inputs/dev.parquet",
            train_sha256=sha256_file(inputs / "train.parquet"),
            dev_sha256=sha256_file(inputs / "dev.parquet"),
            output_dir=f"work/{method}",
            seed=7,
            budget_cap_micro_usd=0,
        )

    def run(self, method: str) -> tuple[JobHandle, Path, ArtifactManifest]:
        backend = load_backend("local-cpu", project_root=self.root)
        handle = backend.submit(self.spec(method))
        status = wait_for_job(backend, handle, timeout_s=120, poll_s=0.05)
        assert status.state == "succeeded", status.message
        dest = self.root / "artifacts" / method
        return handle, dest, backend.fetch_artifacts(handle, dest)


def make_bench(root: Path) -> Bench:
    write_split_pair(root / "inputs")
    return Bench(root)


@pytest.fixture
def bench(tmp_path: Path) -> Bench:
    return make_bench(tmp_path / "project")


@pytest.fixture
def new_bench(tmp_path: Path):
    return lambda name: make_bench(tmp_path / name)


@pytest.fixture
def sklearn_extra() -> None:
    if importlib.util.find_spec("sklearn") is None:
        pytest.skip("the train extra is not installed")
