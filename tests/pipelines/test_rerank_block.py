"""The reranker step, on the CPU with a fake `local-cuda` backend. All data is synthetic."""

import json
from dataclasses import dataclass, field
from pathlib import Path

import pyarrow.parquet
import pytest
import yaml

from subledger.api import pipelines as pipelines_module
from subledger.backends.base import (
    MANIFEST_FILE,
    ArtifactFile,
    BackendProtocol,
    JobSpec,
)
from subledger.backends.conformance import WORKER_GROUP
from subledger.backends.torch_common.params import load_settings
from subledger.core.ids import canonical_json, sha256_file
from subledger.storage.project import Project
from subledger.taskspec.models import TaskSpec
from tests.cli.conftest import Cli, cli
from tests.pipelines.test_match_run import EXAMPLES, MATCH_TASK, example, match_project
from tests.scoring.conftest import write_artifact

__all__ = ["cli", "use_fake_cuda"]

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)


@dataclass(frozen=True)
class _Capabilities:
    data_leaves_machine: bool = False
    requires_network: bool = False
    version: str = "1"
    hardware: tuple[str, ...] = ("cpu", "mlx", "cuda")  # the fake runs on any machine


@dataclass(frozen=True)
class _Quote:
    quote_micro_usd: int = 0


@dataclass
class _FakeCuda:
    """Stands in for `local-cuda`: keeps the job and writes a constant pair classifier."""

    jobs: list[JobSpec] = field(default_factory=list[JobSpec])

    def capabilities(self) -> _Capabilities:
        return _Capabilities()

    def estimate(self, job: JobSpec) -> _Quote:
        return _Quote()

    def train(self, project: Project, job: JobSpec) -> str:
        self.jobs.append(job)
        directory = project.root / job.output_dir
        manifest = write_artifact(directory, "majority", 0.5, ["yes", "no"])
        model = directory / "majority.json"
        model.write_bytes(canonical_json({"label": "yes", "share_num": 1, "share_den": 2}))
        listed = ArtifactFile(
            path=model.name, sha256=sha256_file(model), bytes=model.stat().st_size
        )
        patched = manifest.model_copy(
            update={"files": [*manifest.files, listed], "label_field": "match"}
        )
        (directory / MANIFEST_FILE).write_bytes(canonical_json(patched.model_dump(mode="json")))
        return "job_fake"


def use_fake_cuda(monkeypatch: pytest.MonkeyPatch) -> _FakeCuda:
    """Put the fake in the place of `local-cuda` for the pipeline operations."""
    fake = _FakeCuda()
    real_load, real_run = pipelines_module.load_backend, pipelines_module.run_job

    def load(name: str, *, project_root: Path) -> object:
        return fake if name == "local-cuda" else real_load(name, project_root=project_root)

    def run_job(project: Project, job: JobSpec, spec: TaskSpec, backend: BackendProtocol) -> str:
        if job.backend == "local-cuda":
            return fake.train(project, job)
        return real_run(project, job, spec, backend)

    monkeypatch.setattr(pipelines_module, "load_backend", load)
    monkeypatch.setattr(pipelines_module, "run_job", run_job)
    monkeypatch.setattr(pipelines_module, "require_weights", lambda *_: None)
    return fake


def _rows(path: Path) -> list[tuple[str, dict[str, object], dict[str, object]]]:
    found = pyarrow.parquet.read_table(path).to_pylist()
    return [
        (str(r["row_id"]), json.loads(r["input_json"]), json.loads(r["label_json"])) for r in found
    ]


def test_req_015_24_one_step_swap_and_train_cases_only(
    cli: Cli, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-24: `train.pair_reranker@1` MUST replace `train.pair_logreg@1` by a change to one
    step, and its training pairs MUST come from train cases only."""
    logreg = example("pipeline-pair-logreg.yaml", "ds_0")
    reranker = example("pipeline-pair-reranker.yaml", "ds_0")
    changed = [name for name in logreg["steps"] if logreg["steps"][name] != reranker["steps"][name]]
    assert changed == ["model"]
    assert reranker["steps"]["model"]["uses"] == "train.pair_reranker@1"
    assert {**logreg, "steps": None} == {**reranker, "steps": None}

    fake = use_fake_cuda(monkeypatch)
    project = match_project(cli, tmp_path)
    task = project.root / "tasks" / MATCH_TASK / "task.yaml"
    assert task.read_text("utf-8") == (EXAMPLES / "task.yaml").read_text("utf-8")  # as shipped
    pipeline_file = project.root / "checked.yaml"
    document = example("pipeline-pair-reranker.yaml", project.dataset_id)
    pipeline_file.write_text(yaml.safe_dump(document, sort_keys=False), "utf-8")
    checked = project.run("pipeline", "check", "--file", str(pipeline_file))
    assert checked.code == 0, checked.stdout
    assert not fake.jobs  # a check trains nothing
    plan_hash = checked.envelope["data"]["plan_hash"]
    ran = project.run("pipeline", "run", "--file", str(pipeline_file), "--plan-hash", plan_hash)
    assert ran.code == 0, ran.stdout
    run_dir = project.root / "runs" / ran.envelope["data"]["run_id"]

    [job] = fake.jobs
    assert (job.method, job.base_model) == ("pair_reranker", "qwen3-reranker-0.6b")
    assert "payee_field" not in job.params
    assert load_settings(job).text_fields == ["query", "document"]  # the real backend takes it
    assert json.loads((run_dir / "config.json").read_bytes())["backend"] == "local-cuda"

    cases = {
        split: {row_id for row_id, _, _ in _rows(run_dir / "inputs" / f"{split}.parquet")}
        for split in ("train", "dev")
    }
    assert cases["train"].isdisjoint(cases["dev"])
    for split, path in (("train", job.train_path), ("dev", job.dev_path)):
        rows = _rows(project.root / path)
        assert {row_id.rsplit(":", 1)[0] for row_id, _, _ in rows} <= cases[split]
        assert {tuple(sorted(inputs)) for _, inputs, _ in rows} == {("document", "query")}
        assert {str(label["match"]) for _, _, label in rows} == {"yes", "no"}

    # Scoring loads the reranker in float32: 2273 MB, which a task with 2048 MB refuses.
    text = task.read_text("utf-8")
    assert text.count("max_memory_mb: 3072") == 1
    task.write_text(text.replace("max_memory_mb: 3072", "max_memory_mb: 2048"), "utf-8")
    refused = project.run("pipeline", "check", "--file", str(pipeline_file))
    [fault] = refused.envelope["errors"]
    assert (fault["path"], fault["actual"]) == ("/steps/model/uses", "above the memory limit")
