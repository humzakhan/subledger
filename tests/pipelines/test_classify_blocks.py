"""The GPU Classify steps, checked on the CPU: no model is loaded. All data is synthetic."""

import json
from collections.abc import Mapping
from pathlib import Path

import pytest
import yaml
from pydantic import TypeAdapter

from subledger.backends.base import JobSpec
from subledger.backends.torch_common.lora import needs_four_bit
from subledger.backends.torch_common.params import load_settings
from subledger.core.privacy import PrivacyClass
from subledger.pipelines.checker import Pipeline, check_pipeline, read_document
from subledger.pipelines.registry import BUILTIN_BLOCKS
from subledger.pipelines.types import BlockContext, ModelValue, PairRows, Table
from subledger.registry.loader import load_registry
from subledger.shapes.enums import Shape
from tests.pipelines.conftest import document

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
