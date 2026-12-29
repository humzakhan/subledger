"""The GPU Classify steps: on the CPU with a fake `local-cuda` backend, and one real GPU run
that `tools.check` runs only with `--gpu`. All data is synthetic."""

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pytest
import yaml
from pydantic import TypeAdapter

from subledger.api import pipelines as pipelines_module
from subledger.backends.base import (
    MANIFEST_FILE,
    ArtifactFile,
    BackendProtocol,
    JobSpec,
)
from subledger.backends.conformance import WORKER_GROUP
from subledger.backends.torch_common.lora import needs_four_bit
from subledger.backends.torch_common.params import load_settings
from subledger.core.errors import OpFailure
from subledger.core.ids import canonical_json, sha256_file
from subledger.core.privacy import PrivacyClass
from subledger.pipelines.checker import Pipeline, check_pipeline, read_document
from subledger.pipelines.registry import BUILTIN_BLOCKS
from subledger.pipelines.types import BlockContext, ModelValue, PairRows, Table
from subledger.registry.fetch import default_cache_dir
from subledger.registry.loader import load_registry
from subledger.shapes.enums import Shape
from subledger.storage.project import Project
from subledger.taskspec.models import TaskSpec
from tests.cli import conftest as cli_conftest
from tests.pipelines.conftest import TASK, LockedProject, cli, document, locked, write_pipeline
from tests.scoring.conftest import write_artifact

__all__ = ["cli", "locked"]

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

_REAL_CACHE = default_cache_dir()  # read at import: the test fixtures move the home directory

_STEPS = TypeAdapter(dict[str, dict[str, object]])


def _check(content: Mapping[str, object]) -> Pipeline:
    data = yaml.safe_dump(dict(content), sort_keys=False).encode("utf-8")
    return check_pipeline(read_document(data), Shape.CLASSIFY, BUILTIN_BLOCKS)


@pytest.mark.parametrize(
    ("uses", "config", "quant"),
    [
        ("train.embedding_head@1", {"backend": "local-cuda", "c_milli": 500}, "fp32"),
        ("train.lora@1", {"backend": "local-cuda", "base_model": "qwen3.5-0.8b"}, "fp16"),
        ("train.lora@1", {"backend": "local-cuda", "base_model": "qwen3.5-4b"}, "q4"),
        ("train.lora@1", {"backend": "local-mlx", "base_model": "qwen3.5-4b"}, "fp16"),
    ],
)
def test_req_015_33_one_step_swap(
    uses: str, config: dict[str, object], quant: str, tmp_path: Path
) -> None:
    """REQ-015-33: `train.embedding_head@1` and `train.lora@1` MUST each replace
    `train.tfidf_logreg@1` by a change to one step."""
    before = document()
    steps = _STEPS.validate_python(before["steps"])
    model = {**steps["model"], "uses": uses, "config": config}
    pipeline = _check({**before, "steps": {**steps, "model": model}})  # every other step is as was

    step = next(item for item in pipeline.steps if item.name == "model")
    jobs: list[tuple[str, dict[str, int | str], str]] = []

    def train(
        step: str,
        method: str,
        params: Mapping[str, int | str],
        *,
        folder: str,
        data: PairRows | None = None,
    ) -> ModelValue:
        jobs.append((method, dict(params), folder))
        return ModelValue(folder, tmp_path / folder)

    context = BlockContext(
        "model", 7, "tag", ("a", "b"), "1/20", "0" * 64, Table(()), tmp_path, train
    )
    assert step.block.run is not None
    outputs = step.block.run(context, step.config, {})

    method = uses.removeprefix("train.").removesuffix("@1")
    [(sent, params, folder)] = jobs
    assert (sent, folder, outputs) == (
        method,
        "model",
        {"model": ModelValue("model", tmp_path / "model")},
    )
    # the backend that will run the job takes what the step sends, beside the keys of the task
    task_keys = {
        "text_fields": "description",
        "label_field": "tag",
        "payee_field": "payee",
        "labels_json": json.dumps(["a", "b"]),
        "max_accepted_error": "1/20",
    }
    base_model = step.config.model_dump()["base_model"]
    spec = JobSpec(
        schema_version=1,
        run_id="run_0",
        task="tag",
        task_version=1,
        task_spec_hash="0" * 64,
        privacy_class=PrivacyClass.LOCAL_ONLY,
        backend=str(config["backend"]),
        base_model=base_model,
        method=method,
        params={**task_keys, **params},
        dataset_hash="0" * 64,
        train_path="t",
        dev_path="d",
        train_sha256="0" * 64,
        dev_sha256="0" * 64,
        output_dir="o",
        seed=7,
        budget_cap_micro_usd=0,
    )
    load_settings(spec)
    # the precision the step states is the one the backend uses, so V10 sizes the right one
    assert step.config.model_dump()["quant"] == quant
    entry = load_registry().get(base_model)
    four_bit = config["backend"] == "local-cuda" and needs_four_bit(entry.params_total)
    assert (quant == "q4") is four_bit


def _swapped(dataset_id: str, uses: str, config: Mapping[str, object]) -> dict[str, object]:
    """The composed pipeline with only the model step changed."""
    before = document(dataset_id)
    steps = _STEPS.validate_python(before["steps"])
    model = {**steps["model"], "uses": uses, "config": dict(config)}
    return {**before, "steps": {**steps, "model": model}}


@dataclass(frozen=True)
class _Capabilities:
    data_leaves_machine: bool = False
    requires_network: bool = False
    version: str = "1"
    hardware: tuple[str, ...] = ("cuda",)


@dataclass(frozen=True)
class _Quote:
    quote_micro_usd: int


@dataclass
class _FakeCuda:
    """Stands in for `local-cuda`: keeps the job and writes a constant classifier."""

    jobs: list[JobSpec] = field(default_factory=list[JobSpec])
    quote_micro_usd: int = 0

    def capabilities(self) -> _Capabilities:
        return _Capabilities()

    def estimate(self, job: JobSpec) -> _Quote:
        return _Quote(self.quote_micro_usd)

    def train(self, project: Project, job: JobSpec) -> str:
        self.jobs.append(job)
        directory = project.root / job.output_dir
        labels = ["alpha", "bravo"]
        manifest = write_artifact(directory, "majority", 0.5, labels, dataset_hash=job.dataset_hash)
        model = directory / "majority.json"
        model.write_bytes(canonical_json({"label": "alpha", "share_num": 1, "share_den": 2}))
        listed = ArtifactFile(
            path=model.name, sha256=sha256_file(model), bytes=model.stat().st_size
        )
        patched = manifest.model_copy(
            update={"files": [*manifest.files, listed], "label_field": "tag"}
        )
        (directory / MANIFEST_FILE).write_bytes(canonical_json(patched.model_dump(mode="json")))
        return "job_fake"


def _machine(monkeypatch: pytest.MonkeyPatch, accelerator: str) -> None:
    facts = {
        "os": "linux",
        "arch": "x86_64",
        "accelerator": accelerator,
        "accelerator_ready": True,
        "cpu_cores": 8,
        "ram_mb": 32_000,
        "ram_known": True,
        "vram_mb": 12_000 if accelerator == "cuda" else None,
    }
    monkeypatch.setenv("SUBLEDGER_HARDWARE", json.dumps(facts))


@pytest.fixture
def roomy(monkeypatch: pytest.MonkeyPatch) -> None:
    """Give the test task room for a model with weights. The carve locks the gate, and the
    limits are part of it, so they are written before."""
    real = cli_conftest.write_task

    def write_task(root: Path, labels: Sequence[str], privacy_class: str) -> None:
        real(root, labels, privacy_class)
        path = root / "tasks" / TASK / "task.yaml"
        text = path.read_text("utf-8")
        assert "limits:" not in text  # the default allows too little
        path.write_text(f"{text}limits: {{max_memory_mb: 8192}}\n", "utf-8")

    monkeypatch.setattr(cli_conftest, "write_task", write_task)


@pytest.mark.parametrize(
    ("uses", "config", "base_model"),
    [
        ("train.embedding_head@1", {"backend": "local-cuda"}, "qwen3-embedding-0.6b"),
        (
            "train.lora@1",
            {"backend": "local-cuda", "base_model": "qwen3.5-0.8b"},
            "qwen3.5-0.8b",
        ),
    ],
)
@pytest.mark.usefixtures("roomy")
def test_req_015_33_the_swapped_step_runs_on_its_backend(
    uses: str,
    config: dict[str, object],
    base_model: str,
    locked: Callable[..., LockedProject],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-015-33: `train.embedding_head@1` and `train.lora@1` MUST each replace
    `train.tfidf_logreg@1` by a change to one step."""
    fake, weights = _FakeCuda(), list[str | None]()
    real_load, real_run = pipelines_module.load_backend, pipelines_module.run_job

    def load(name: str, *, project_root: Path) -> object:
        return fake if name == "local-cuda" else real_load(name, project_root=project_root)

    def run_job(project: Project, job: JobSpec, spec: TaskSpec, backend: BackendProtocol) -> str:
        if job.backend == "local-cuda":
            return fake.train(project, job)
        return real_run(project, job, spec, backend)

    monkeypatch.setattr(pipelines_module, "load_backend", load)
    monkeypatch.setattr(pipelines_module, "run_job", run_job)
    monkeypatch.setattr(pipelines_module, "require_weights", lambda ref, _: weights.append(ref))
    project = locked()
    path = str(write_pipeline(project.root, _swapped(project.dataset_id, uses, config)))

    _machine(monkeypatch, "cpu")  # V10 reads what the backend of this step needs
    refused = project.run("pipeline", "check", "--file", path)
    assert [fault["actual"] for fault in refused.envelope["errors"]] == [
        "does not fit this machine"
    ]

    _machine(monkeypatch, "cuda")
    fake.quote_micro_usd = 3  # V11 reads the quote of that backend
    priced = project.run("pipeline", "check", "--file", path)
    assert [fault["message"][:3] for fault in priced.envelope["errors"]] == ["V11"]
    fake.quote_micro_usd = 0
    checked = project.run("pipeline", "check", "--file", path)
    assert checked.code == 0, checked.stdout
    plan_hash = checked.envelope["data"]["plan_hash"]
    ran = project.run("pipeline", "run", "--file", path, "--plan-hash", plan_hash)
    assert ran.code == 0, ran.stdout

    [job] = fake.jobs
    assert (job.backend, job.base_model) == ("local-cuda", base_model)
    assert weights == [base_model]
    run_id = ran.envelope["data"]["run_id"]
    scored = project.run("eval", "run", "--task", TASK, "--run", run_id)
    # it is scored: a report exists. A constant model passes no gate.
    assert scored.envelope["data"]["run_id"] == run_id, scored.stdout


def test_req_015_33_the_precision_is_fixed_and_shown(
    locked: Callable[..., LockedProject],
) -> None:
    """REQ-015-33: `train.embedding_head@1` and `train.lora@1` MUST each replace
    `train.tfidf_logreg@1` by a change to one step. Their `quant` is fixed and `block show` gives
    it, so a file that names another value is at fault."""
    project = locked()
    for uses, allowed in (("train.embedding_head@1", "fp32"), ("train.lora@1", "q4")):
        shown = project.run("block", "show", uses)
        assert shown.code == 0, shown.stdout
        assert f'"{allowed}"' in json.dumps(shown.envelope["data"])
        assert "quant" in json.dumps(shown.envelope["data"])

    for uses, config in (
        ("train.embedding_head@1", {"backend": "local-cuda", "quant": "q4"}),
        ("train.lora@1", {"backend": "local-cuda", "base_model": "qwen3.5-4b", "quant": "fp16"}),
        ("train.lora@1", {"backend": "local-mlx", "base_model": "qwen3.5-4b", "quant": "q4"}),
    ):
        with pytest.raises(OpFailure) as refused:
            _check(_swapped("ds_0000000000000000", uses, config))
        [fault] = refused.value.errors
        assert fault.message.startswith("V1 /steps/model/config")


@pytest.mark.parametrize("name", ["majority", "lora", "embedding_head", "chain"])
def test_req_015_33_a_model_step_may_not_take_a_reserved_name(name: str) -> None:
    """REQ-015-33: `train.embedding_head@1` and `train.lora@1` MUST each replace
    `train.tfidf_logreg@1` by a change to one step. A model step keeps its model in a folder of
    its name, so it may not take the folder of a comparator, of a job or of the chain."""
    content = document()
    steps = _STEPS.validate_python(content["steps"])
    model = steps.pop("model")
    if name == "chain":
        steps["frozen"] = steps.pop("chain")
    steps["output"]["in"] = {"rows": "rows.rows", "model": f"{name}.model"}
    with pytest.raises(OpFailure) as refused:
        _check({**content, "steps": {**steps, name: model}})
    assert [item.message.partition(": ")[0] for item in refused.value.errors] == [
        f"V1 /steps/{name}"
    ]


@pytest.mark.gpu
@pytest.mark.parametrize(
    ("uses", "config", "base_model"),
    [
        ("train.embedding_head@1", {"backend": "local-cuda"}, "qwen3-embedding-0.6b"),
        (
            "train.lora@1",
            {"backend": "local-cuda", "base_model": "qwen3.5-0.8b"},
            "qwen3.5-0.8b",
        ),
    ],
)
@pytest.mark.usefixtures("roomy")
def test_req_015_33_real_gpu_run(
    uses: str,
    config: dict[str, object],
    base_model: str,
    locked: Callable[..., LockedProject],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-015-33: `train.embedding_head@1` and `train.lora@1` MUST each replace
    `train.tfidf_logreg@1` by a change to one step. Real weights, on a CUDA card."""
    torch = pytest.importorskip("torch")
    if not torch.cuda.is_available():
        pytest.skip("no CUDA device")
    monkeypatch.setenv("SUBLEDGER_MODEL_CACHE", str(_REAL_CACHE))
    if not (_REAL_CACHE / base_model).is_dir():
        pytest.skip(f"run `subledger model fetch {base_model}` first")
    project = locked()
    path = str(write_pipeline(project.root, _swapped(project.dataset_id, uses, config)))

    ran = project.run("pipeline", "run", "--file", path)

    assert ran.code == 0, ran.stdout
    run_dir = project.root / "runs" / ran.envelope["data"]["run_id"]
    manifest = json.loads((run_dir / "artifacts" / "model" / MANIFEST_FILE).read_bytes())
    assert manifest["base_model"] == base_model
    scored = project.run("eval", "run", "--task", TASK, "--run", run_dir.name)
    assert scored.envelope["data"]["run_id"] == run_dir.name, scored.stdout  # a report exists
