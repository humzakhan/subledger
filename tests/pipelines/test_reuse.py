"""A finished step is copied only when nothing it depends on changed. All data is synthetic."""

import dataclasses
import importlib.util
import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import pytest
import yaml

from subledger.api import pipelines as pipelines_module
from subledger.backends import local_cuda, local_mlx
from subledger.backends.conformance import WORKER_GROUP
from subledger.pipelines import reuse
from subledger.pipelines.builtin.train import TfidfConfig
from subledger.pipelines.checker import CheckedStep, Pipeline, check_pipeline, read_document
from subledger.pipelines.executor import RunSetup, key_parts
from subledger.pipelines.registry import BUILTIN_BLOCKS
from subledger.pipelines.reuse import Code, Environment, KeyParts, step_key, unchanged
from subledger.pipelines.types import Block, ModelValue, PairRows, Record, Table
from subledger.shapes.enums import Shape
from tests.cli.conftest import Cli
from tests.pipelines.conftest import TASK, LockedProject, document, write_pipeline
from tests.pipelines.test_match_run import MATCH_TASK, example, match_project
from tests.pipelines.test_rerank_block import use_fake_cuda

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

_AFTER_SOURCE = ["baselines", "model", "output", "threshold", "chain"]


def _run(project: LockedProject, content: dict[str, object]) -> Path:
    path = write_pipeline(project.root, content)
    result = project.run("pipeline", "run", "--file", str(path))
    assert result.code == 0, result.stdout
    return project.root / "runs" / result.envelope["data"]["run_id"]


def _steps(project: LockedProject, run_dir: Path) -> dict[str, dict[str, Any]]:
    result = project.run("pipeline", "show", "--run", run_dir.name)
    assert result.code == 0, result.stdout
    return {step["step"]: step for step in result.envelope["data"]["steps"]}


def _reused(project: LockedProject, run_dir: Path) -> list[str]:
    return [name for name, step in _steps(project, run_dir).items() if step["reused"]]


def _chain(run_dir: Path) -> dict[str, bytes]:
    folder = run_dir / "artifacts" / "chain"
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }


def _edit(path: Path) -> None:
    path.write_bytes(path.read_bytes() + b" ")


def _no_training(
    step: str,
    method: str,
    params: Mapping[str, int | str],
    *,
    folder: str,
    data: PairRows | None = None,
) -> ModelValue:
    raise AssertionError  # making a key runs nothing


def _other_code(*_: object) -> dict[str, object]:
    """Stands for a block whose function is in another file."""
    return {}


def _keys_change_with_each_input() -> None:
    """Call `key_parts` with one real input changed at a time."""
    content = yaml.safe_dump(document()).encode()
    pipeline = check_pipeline(read_document(content), Shape.CLASSIFY, BUILTIN_BLOCKS)
    step = next(item for item in pipeline.steps if item.name == "model")
    code = Code("package", {"numpy": "1.0"}, "3.12.0")
    environment = Environment("local-cpu", "1", code, "windows/x86_64/cpu")
    setup = RunSetup(
        run_dir=Path(),
        rows=(),
        label_field="tag",
        labels=("a", "b"),
        max_accepted_error="0.05",
        dataset_hash="dh_1",
        train=_no_training,
        environment=environment,
        task_params={"text_fields": "description"},
        revisions={"model": {"a-model": "r1"}},
    )
    table = Table((Record("row_1", "train", {"description": "x"}, "a"),))
    inputs: dict[str, object] = {"train": table, "dev": table}
    upstream: dict[str, str | None] = {"rows": "k1"}
    files = {"train": "t1", "dev": "d1"}

    def parts(  # noqa: PLR0913 - one argument for each input of `key_parts`
        *,
        pipeline: Pipeline = pipeline,
        setup: RunSetup = setup,
        step: CheckedStep = step,
        inputs: Mapping[str, object] = inputs,
        upstream: Mapping[str, str | None] = upstream,
        files: Mapping[str, str] = files,
    ) -> KeyParts:
        return key_parts(pipeline, setup, step, inputs, upstream, files)

    def on(**changes: Any) -> KeyParts:
        return parts(setup=dataclasses.replace(setup, **changes))

    def machine(**changes: Any) -> KeyParts:
        return on(environment=dataclasses.replace(environment, **changes))

    def block(found: Block) -> KeyParts:
        return parts(step=dataclasses.replace(step, block=found))

    descriptor = step.block.descriptor.model_copy(update={"version": 2})
    named = step.block.descriptor.model_copy(update={"name": "train.other"})
    other_row = Table((Record("row_1", "train", {"description": "y"}, "a"),))
    changed: dict[str, KeyParts] = {
        "block": block(dataclasses.replace(step.block, descriptor=named)),
        "version": block(dataclasses.replace(step.block, descriptor=descriptor)),
        "block code": block(dataclasses.replace(step.block, run=_other_code)),
        "backend": machine(backend="local-cuda"),
        "backend version": machine(backend_version="2"),
        "backend code": machine(code=dataclasses.replace(code, package="edited")),
        "library version": machine(code=dataclasses.replace(code, libraries={"numpy": "2.0"})),
        "python version": machine(code=dataclasses.replace(code, python="3.12.1")),
        "accelerator": machine(accelerator="linux/x86_64/cuda"),
        "config": parts(step=dataclasses.replace(step, config=TfidfConfig(c_milli=500))),
        "input rows": parts(inputs={"train": other_row, "dev": table}),
        "input maker": parts(upstream={"rows": "k2"}),
        "train file": parts(files={"train": "t2", "dev": "d1"}),
        "dev file": parts(files={"train": "t1", "dev": "d2"}),
        "task parameters": on(task_params={"text_fields": "date"}),
        "base model revision": on(revisions={"model": {"a-model": "r2"}}),
        "base model precision": on(revisions={"model": {"a-model": ["r1", "q4"]}}),
        "job backend": on(step_backends={"model": ("local-cuda", "1")}),
        "job backend version": on(step_backends={"model": ("local-cpu", "2")}),
        "match fields": on(shape_config={"amount_field": "amount"}),
        "seed": parts(pipeline=dataclasses.replace(pipeline, seed=1)),
        "step name": parts(step=dataclasses.replace(step, name="model_2")),
        "label field": on(label_field="other"),
        "labels": on(labels=("a", "c")),
        "error limit": on(max_accepted_error="0.01"),
        "dataset hash": on(dataset_hash="dh_2"),
    }
    base = parts()
    assert step_key(parts()) == step_key(base)
    for name, found in changed.items():
        assert step_key(found) != step_key(base), name
    # A new field of the key needs its own case here.
    covered = {
        field.name
        for field in dataclasses.fields(KeyParts)
        for found in changed.values()
        if getattr(found, field.name) != getattr(base, field.name)
    }
    assert covered == {field.name for field in dataclasses.fields(KeyParts)}


def test_req_015_12_each_key_field_matters(locked: Callable[..., LockedProject]) -> None:
    """REQ-015-12: A finished step MUST be reused only when every field of its step key is equal
    and its files still match their hashes, and a change to any one field MUST run that step and
    every step that depends on it."""
    _keys_change_with_each_input()

    project = locked()
    content = document(project.dataset_id)
    fresh = _run(project, content)
    assert _reused(project, fresh) == []

    again = _run(project, content)
    assert _reused(project, again) == _AFTER_SOURCE
    assert _chain(again) == _chain(fresh)
    assert (again / "dev_metrics.json").read_bytes() == (fresh / "dev_metrics.json").read_bytes()
    locked_steps = json.loads((again / "pipeline.lock.json").read_text())["steps"]
    assert locked_steps["model"]["job_ids"] == []
    # The run records which steps were reused and from which run (RISK-16).
    sources = {name: step["reused_from"] for name, step in _steps(project, again).items()}
    assert sources == {"rows": None, **dict.fromkeys(_AFTER_SOURCE, fresh.name)}
    assert {name: step["reused_from"] for name, step in locked_steps.items()} == sources
    scored = project.run("eval", "run", "--task", TASK, "--run", again.name)
    assert scored.code in (0, 4), scored.stdout
    assert scored.envelope["data"] is not None, scored.stdout

    # One changed setting runs that step and every step that follows from it.
    steps = content["steps"]
    assert isinstance(steps, dict)
    steps["model"]["config"] = {"c_milli": 500}
    assert _reused(project, _run(project, content)) == ["baselines"]

    # An edited file is not copied: its step and the steps after it run again.
    steps["model"]["config"] = {"c_milli": 250}
    _run(project, content)
    for edited, kept in (
        ("artifacts/model/decision.json", ["baselines"]),
        ("steps/output/predictions.json", ["baselines", "model"]),
        ("steps/threshold/threshold.json", ["baselines", "model", "output"]),
        ("artifacts/chain/chain.json", ["baselines", "model", "output", "threshold"]),
    ):
        copies = list((project.root / "runs").glob(f"*/{edited}"))
        assert copies, edited
        for copy in copies:
            _edit(copy)
        assert _reused(project, _run(project, content)) == kept, edited


def test_req_015_12_a_damaged_step_runs_again(locked: Callable[..., LockedProject]) -> None:
    """REQ-015-12: A stored step that fails its hash check MUST run again, and MUST NOT stop
    this run or a later one."""
    project = locked()
    content = document(project.dataset_id)
    first = _run(project, content)
    for name, kept in (
        ("model", ["baselines"]),
        ("chain", ["baselines", "model", "output", "threshold"]),
    ):
        # The files are copied and match, and then a hash of the record does not.
        for path in (project.root / "runs").glob(f"*/steps/{name}/step.json"):
            claim = json.loads(path.read_text(encoding="utf-8"))
            for output in claim["outputs"].values():
                output["digest"] = "0" * 64
            path.write_text(json.dumps(claim), encoding="utf-8")
        again = _run(project, content)
        assert _reused(project, again) == kept, name
        assert _chain(again) == _chain(first)
        later = _run(project, content)
        assert _reused(project, later) == _AFTER_SOURCE, name
        assert _chain(later) == _chain(first)


def _edited_block(folder: Path) -> None:
    """A block whose own file changes after it was loaded."""
    path = folder / "synthetic_block.py"
    path.write_text("def apply(config, models, rows):\n    return []\n", "utf-8")
    spec = importlib.util.spec_from_file_location("synthetic_block", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    block = Block(BUILTIN_BLOCKS["apply.classifier@1"].descriptor, apply=module.apply)
    assert unchanged([block])
    path.write_text("def apply(config, models, rows):\n    return [{}]\n", "utf-8")
    assert not unchanged([block])


def test_req_015_12_changed_code_reuses_nothing(
    locked: Callable[..., LockedProject], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """REQ-015-12 and section 1.6: the code and versions of a key are those the process loaded.
    When the disk no longer matches, no step is reused and no step key is stored."""
    _edited_block(tmp_path)
    project = locked()
    content = document(project.dataset_id)
    _run(project, content)

    def keys(run_dir: Path) -> set[str | None]:
        found = (run_dir / "steps").glob("*/step.json")
        return {json.loads(path.read_text(encoding="utf-8"))["key"] for path in found}

    def planned() -> list[str]:
        path = write_pipeline(project.root, content)
        result = project.run("pipeline", "check", "--file", str(path))
        return [step["step"] for step in result.envelope["data"]["steps"] if step["reused"]]

    for name, value in (("_package_hash", "edited"), ("_installed", "9.9")):
        with monkeypatch.context() as patch:
            patch.setattr(reuse, name, lambda *_, found=value: found)
            assert planned() == []
            changed = _run(project, content)
            assert _reused(project, changed) == [], name
            assert keys(changed) == {None}, name
    assert planned() == _AFTER_SOURCE

    # An edit while the run is on: a training job loads the code from disk.
    edited: list[bool] = []
    package_hash = reuse._package_hash  # pyright: ignore[reportPrivateUsage] - the disk read
    run_job = pipelines_module.run_job

    def job_after_edit(*args: Any) -> str:
        edited.append(True)
        return run_job(*args)

    content["seed"] = 7  # so that nothing is reused and every step runs
    monkeypatch.setattr(reuse, "_package_hash", lambda: "new" if edited else package_hash())
    monkeypatch.setattr(pipelines_module, "run_job", job_after_edit)
    assert keys(_run(project, content)) == {None}
    assert edited


def test_req_015_13_reuse_takes_current_class(locked: Callable[..., LockedProject]) -> None:
    """REQ-015-13: Reused output MUST carry the privacy class and evidence of the current task
    and data."""
    project = locked()
    content = document(project.dataset_id)
    first = _run(project, content)
    for record in (first / "steps").glob("*/step.json"):
        claim = json.loads(record.read_text(encoding="utf-8"))
        claim |= {"privacy_class": "public", "evidence": "real"}
        record.write_text(json.dumps(claim), encoding="utf-8")
    second = _run(project, content)
    assert _reused(project, second) == _AFTER_SOURCE
    for step in _steps(project, second).values():
        assert (step["privacy_class"], step["evidence"]) == ("local_only", "smoke")
    lock = json.loads((second / "pipeline.lock.json").read_text(encoding="utf-8"))
    assert (lock["privacy_class"], lock["evidence"]) == ("local_only", "smoke")
    config = json.loads((second / "config.json").read_text(encoding="utf-8"))
    assert "local_only" in json.dumps(config)


_MATCH_AFTER_SOURCE = ["baselines", "pairs", "model", "scores", "links", "threshold", "chain"]


def test_req_015_12_a_match_step_is_reused(cli: Cli, tmp_path: Path) -> None:
    """REQ-015-12: A finished step MUST be reused only when every field of its step key is equal
    and its files still match their hashes (a Match pipeline, with its pairs as a table)."""
    project = match_project(cli, tmp_path)
    content = example("pipeline-pair-logreg.yaml", project.dataset_id)
    path = write_pipeline(project.root, content)
    checked = project.run("pipeline", "check", "--file", str(path))
    assert checked.code == 0, checked.stdout

    # `check` and `run` read the same rows, so the hash of the check is current for the run.
    plan_hash = checked.envelope["data"]["plan_hash"]
    ran = project.run("pipeline", "run", "--file", str(path), "--plan-hash", plan_hash)
    assert ran.code == 0, ran.stdout
    fresh = project.root / "runs" / ran.envelope["data"]["run_id"]

    again = _run(project, content)
    assert _reused(project, again) == _MATCH_AFTER_SOURCE
    assert _chain(again) == _chain(fresh)
    assert (again / "dev_metrics.json").read_bytes() == (fresh / "dev_metrics.json").read_bytes()
    pairs = "steps/pairs/pairs.parquet"
    assert (again / pairs).read_bytes() == (fresh / pairs).read_bytes()
    scored = project.run("eval", "run", "--task", MATCH_TASK, "--run", again.name)
    assert scored.code in (0, 4), scored.stdout

    # The pairs and all that follows from them run again. The baselines do not train again.
    content["steps"]["pairs"]["config"] = {"window_days": 4}
    changed = _run(project, content)
    assert _reused(project, changed) == ["baselines"]
    lock = json.loads((changed / "pipeline.lock.json").read_text())["steps"]
    assert (lock["baselines"]["job_ids"], len(lock["model"]["job_ids"])) == ([], 1)

    # The Parquet view of a table is checked too: an edited one is not copied.
    for copy in (project.root / "runs").glob(f"*/{pairs}"):
        _edit(copy)
    assert _reused(project, _run(project, content)) == ["baselines"]


def test_req_015_12_a_changed_gpu_library_reuses_nothing(
    cli: Cli, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-12: A finished step MUST be reused only when every field of its step key is equal
    (the library versions, with every library that a GPU backend or one of its methods uses)."""
    needed = {*local_cuda.MODULES, *local_mlx.MODULES}
    for methods in (local_cuda.METHODS, local_mlx.METHODS):
        needed |= {library for method in methods.values() for library in method.libraries}
    assert {name.replace("_", "-") for name in needed} <= set(reuse.LOADED.libraries)

    use_fake_cuda(monkeypatch)
    project = match_project(cli, tmp_path)
    content = example("pipeline-pair-reranker.yaml", project.dataset_id)
    affected = {"model", "scores", "links", "threshold", "chain"}
    _run(project, content)
    assert affected <= set(_reused(project, _run(project, content)))

    installed: Callable[[str], str] = reuse._installed  # pyright: ignore[reportPrivateUsage] - stands for an upgrade
    for library in ("tokenizers", "accelerate", "bitsandbytes"):
        with monkeypatch.context() as patch:
            upgraded: Callable[[str], str] = lambda name, new=library: (  # noqa: E731
                "999" if name == new else installed(name)
            )
            patch.setattr(reuse, "_installed", upgraded)
            patch.setattr(reuse, "LOADED", reuse.code_on_disk())  # as a new process loads it
            found = set(_reused(project, _run(project, content)))
        assert not found & affected, library
