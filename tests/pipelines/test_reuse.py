"""A finished step is copied only when nothing it depends on changed. All data is synthetic."""

import dataclasses
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from subledger.backends.conformance import WORKER_GROUP
from subledger.pipelines.reuse import KeyParts, step_key
from tests.pipelines.conftest import TASK, LockedProject, document, write_pipeline

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

_AFTER_SOURCE = ["baselines", "model", "output", "threshold", "chain"]
_KEY = KeyParts(
    block="apply.classifier",
    version=1,
    block_code="a",
    backend="local-cpu",
    backend_version="1",
    backend_code="b",
    config={"c_milli": 1},
    inputs={"rows": {"key": "k", "port": "rows", "value": "v"}},
    context={"seed": 1},
    files={"train": "t"},
    task_params={"text_fields": "description"},
    base_model_revision=None,
    libraries={"numpy": "1"},
    accelerator="windows/x86_64/cpu",
)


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


def test_req_015_12_each_key_field_matters(locked: Callable[..., LockedProject]) -> None:
    """REQ-015-12: A finished step MUST be reused only when every field of its step key is equal
    and its files still match their hashes, and a change to any one field MUST run that step and
    every step after it."""
    changed: dict[str, object] = {
        "version": 2,
        "config": {"c_milli": 2},
        "inputs": {"rows": {"key": "k", "port": "rows", "value": "w"}},
        "context": {"seed": 2},
        "files": {"train": "u"},
        "task_params": {"text_fields": "date"},
        "base_model_revision": "r1",
        "libraries": {"numpy": "2"},
    }
    for field in dataclasses.fields(KeyParts):
        other = dataclasses.replace(_KEY, **{field.name: changed.get(field.name, "other")})
        assert step_key(other) != step_key(_KEY), field.name

    project = locked()
    content = document(project.dataset_id)
    fresh = _run(project, content)
    assert _reused(project, fresh) == []

    again = _run(project, content)
    assert _reused(project, again) == _AFTER_SOURCE
    assert _chain(again) == _chain(fresh)
    assert (again / "dev_metrics.json").read_bytes() == (fresh / "dev_metrics.json").read_bytes()
    assert json.loads((again / "pipeline.lock.json").read_text())["steps"]["model"]["job_ids"] == []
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
