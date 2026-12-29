"""`run start`: the order of its checks and the locked holdout (SPEC-013 section 1.5)."""

import dataclasses
import json
from pathlib import Path
from typing import Any, override

import pytest

from subledger.api import run as run_module
from subledger.backends import Capabilities, register_backend, registry
from subledger.backends.conformance import WORKER_GROUP
from subledger.backends.local_cpu import LocalCpuBackend
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.data import holdout
from subledger.data.models import CarveRequest
from subledger.registry.fetch import model_dir
from subledger.registry.loader import load_registry
from subledger.storage.protected import ProtectedStore
from subledger.storage.runs import RunStore
from subledger.surfaces.mcp_calls import call_tool
from subledger.surfaces.mcp_manifest import TOOLS
from subledger.testing.project import DatasetRow, make_project, write_dataset
from tests.cli.conftest import TASK, LockedProject, write_csv, write_task

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

_STEPS = [
    (run_module, "load_task"),  # 1
    (run_module, "require_implemented"),  # 2
    (ProtectedStore, "holdout_state"),  # 3
    (ProtectedStore, "check_binding"),  # 4
    (run_module, "load_backend"),  # 6
    (run_module, "enforce_privacy"),  # 7
    (run_module, "select_rows"),  # 8
    (RunStore, "create"),  # 10
    (run_module, "materialize"),  # 11
]


def _spy(monkeypatch: pytest.MonkeyPatch, owner: object, name: str, calls: list[str]) -> None:
    real = getattr(owner, name)

    def wrapper(*args, **kwargs):
        if name not in calls:
            calls.append(name)
        return real(*args, **kwargs)

    monkeypatch.setattr(owner, name, wrapper)


def _runs(root: Path) -> list[Path]:
    return [p for p in (root / "runs").rglob("*") if p.is_file()]


def _tree(root: Path) -> dict[str, bytes | None]:
    """Every path of the project, with the bytes of each file."""
    return {
        path.relative_to(root).as_posix(): path.read_bytes() if path.is_file() else None
        for path in root.rglob("*")
    }


def _tool(project: LockedProject, name: str, **arguments: object) -> dict[str, Any]:
    """The envelope of one MCP tool call, without the stdio transport."""
    tool = next(tool for tool in TOOLS if tool.name == name)
    arguments["project"] = str(project.root)
    line, _ = call_tool(tool, arguments, on_unexpected=lambda _: None)
    return json.loads(line)


def test_req_013_14_step_order_and_codes(locked, monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-013-14: `run start` MUST perform the steps of section 1.5 in order, MUST stop at the
    first failing step with that step's error code, MUST NOT write any file under `runs/` for a
    failure in steps 1 to 9, and MUST let `RunStore.create` generate the only run ID."""
    project = locked()
    good = ["--task", TASK, "--dataset", project.dataset_id]
    for args, code in (
        (["--task", "no-such-task", "--dataset", project.dataset_id], "E_TASK_NOT_FOUND"),
        (["--task", TASK, "--dataset", project.dataset_id, "--dataset", "ds_" + "0" * 16],
         "E_DATASET_NOT_FOUND"),
        ([*good, "--backend", "no-such-backend"], "E_BACKEND_UNAVAILABLE"),
    ):  # fmt: skip
        before = _tree(project.root)
        result = project.run("run", "start", *args)
        assert result.error_code == code, result.stdout
        assert _tree(project.root) == before, code

    real = run_module.require_implemented
    with monkeypatch.context() as patch:  # 2: a shape with no M0 recipe
        patch.setattr(
            run_module,
            "require_implemented",
            lambda shape: real(shape).model_copy(update={"recipe": None}),
        )
        before = _tree(project.root)
        result = project.run("run", "start", *good)
        assert result.error_code == "E_SHAPE_NOT_IMPLEMENTED", result.stdout
        assert _tree(project.root) == before
        planned = project.run("task", "plan", "--task", TASK)  # the same refusal
        assert planned.error_code == "E_SHAPE_NOT_IMPLEMENTED", planned.stdout

    calls: list[str] = []
    for owner, name in _STEPS:
        _spy(monkeypatch, owner, name, calls)
    run_id = project.start()
    assert calls == [name for _, name in _STEPS]
    assert [p.name for p in (project.root / "runs").iterdir() if p.is_dir()] == [run_id]

    def fail(*_: object, **__: object) -> None:
        raise SubledgerError(ErrorCode.E_JOB_FAILED, "The job did not succeed.")

    monkeypatch.setattr(run_module, "materialize", fail)  # after `RunStore.create`
    failed = project.run("run", "start", *good, "--seed", "7")
    assert failed.error_code == "E_JOB_FAILED", failed.stdout
    (marker,) = (project.root / "runs").glob("*/failed.json")
    assert marker.parent.name != run_id
    assert json.loads(marker.read_text(encoding="utf-8")) == {"code": "E_JOB_FAILED"}


class _GpuBackend(LocalCpuBackend):
    """A SYNTHETIC second backend that offers a model rung. It cannot train."""

    def __init__(self, project_root: Path, not_ready: str | None) -> None:
        super().__init__(project_root)
        self._not_ready = not_ready

    @override
    def capabilities(self) -> Capabilities:
        return (
            super()
            .capabilities()
            .model_copy(
                update={
                    "name": "fake-gpu",
                    "methods": ["embedding_head"],
                    "ready": self._not_ready is None,
                    "not_ready_reason": self._not_ready,
                }
            )
        )


def test_req_013_14_model_rung_not_ready(
    locked, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-013-14: step 6 of section 1.5: the backend of every rung to train is ready and the
    rung's weights are present, else `E_BACKEND_UNAVAILABLE` with the backend's own message and
    hint, and no file is written."""
    project = locked()
    not_ready: list[str | None] = [None]
    monkeypatch.setattr(registry, "_BACKENDS", {})
    register_backend("fake-gpu", lambda root: _GpuBackend(root, not_ready[0]))
    monkeypatch.setattr(run_module, "list_backends", lambda: ["fake-gpu", "local-cpu"])
    cache = tmp_path / "cache"
    monkeypatch.setenv("SUBLEDGER_MODEL_CACHE", str(cache))
    entry = next(e for e in load_registry().entries if e.id == "qwen3-embedding-0.6b")
    run = ["run", "start", "--task", TASK, "--dataset", project.dataset_id]
    run += ["--rung", "embedding_head"]

    before = _tree(project.root)
    for reason, message, hint in (
        ("Install the driver.", "fake-gpu is not ready.", "Install the driver."),
        (
            None,
            f"The weights of {entry.id} are not in the model cache.",
            f"Run: subledger model fetch {entry.id}",
        ),
    ):
        not_ready[0] = reason
        refused = project.run(*run)
        assert refused.error_code == "E_BACKEND_UNAVAILABLE", refused.stdout
        error = refused.envelope["errors"][0]
        assert (error["message"], error["hint"]) == (message, hint)
        assert _tree(project.root) == before

    for name in entry.file_sha256:
        target = model_dir(entry, cache) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.touch()
    # The job's worker process does not know the synthetic backend, so the job fails after the
    # submit, and the code the backend layer raised reaches the caller.
    failed = project.run(*run)
    assert failed.error_code == "E_BACKEND_UNAVAILABLE", failed.stdout
    (config,) = (project.root / "runs").glob("*/config.json")
    assert json.loads(config.read_text(encoding="utf-8"))["backend"] == "fake-gpu"
    specs = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in (project.root / ".subledger" / "jobs").glob("*/jobspec.json")
    ]
    assert {spec["method"]: spec["backend"] for spec in specs} == {
        "majority": "local-cpu",
        "keyword_rules": "local-cpu",
        "payee_lookup": "local-cpu",
        "embedding_head": "fake-gpu",
    }


def test_req_013_14_no_dev_rows(locked, monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-013-14: step 8 of section 1.5: a selection with no dev row fails with `E_VALIDATION`,
    and no file is written."""
    project = locked()
    real = run_module.select_rows
    monkeypatch.setattr(
        run_module, "select_rows", lambda *args: dataclasses.replace(real(*args), dev_ids=())
    )
    before = _tree(project.root)
    result = project.run("run", "start", "--task", TASK, "--dataset", project.dataset_id)
    assert result.error_code == "E_VALIDATION", result.stdout
    assert _tree(project.root) == before


def test_req_013_16_requires_locked_holdout(
    cli,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-013-16: `run start`, `eval run` and `predict run` MUST fail with
    `E_HOLDOUT_NOT_LOCKED` when the task has no completed carve (including a pending one), and
    `run start` MUST NOT materialize a dataset in that case."""
    project = make_project(tmp_path, name="open")
    write_task(project.root, ("alpha", "bravo"), "local_only")
    rows = [
        DatasetRow(
            split,
            {"date": "2024-01-01", "description": f"memo {i}"},
            {"category": "alpha"},
        )
        for i, split in enumerate(("train", "train", "dev"))
    ]
    dataset_id = write_dataset(project, TASK, rows)
    materialized: list[str] = []
    _spy(monkeypatch, run_module, "materialize", materialized)

    def refused() -> None:
        base = ["--task", TASK, "--project", str(project.root), "--json"]
        run = ["--run", "run_" + "0" * 16]
        for args in (
            ["run", "start", "--dataset", dataset_id],
            ["eval", "run", *run],
            ["predict", "run", *run, "--input", "{}"],
        ):
            assert cli(*args, *base).error_code == "E_HOLDOUT_NOT_LOCKED", args
        assert not materialized
        assert not _runs(project.root)

    refused()

    source = tmp_path / "rows.csv"
    write_csv(source, ("alpha", "bravo"))

    def interrupt(step: str) -> None:
        raise KeyboardInterrupt(step)

    request = CarveRequest(task=TASK, file=source, provenance="synthetic")
    with pytest.raises(KeyboardInterrupt):
        holdout.carve(project, request, scorer_hash="0" * 64, checkpoint=interrupt)
    assert project.protected().holdout_state(TASK).carve_state == "pending"
    refused()


def test_req_013_42_rung_selection(locked) -> None:
    """REQ-013-42: `run start` MUST take `--rung` (default `tfidf_logreg`), record it as
    `serving_rung`, submit the job through the job runner to the backend the plan names, and
    refuse a blocked rung before any file is written. The MCP `task_run` tool MUST take the same
    `rung`, and `task_plan` MUST take `family` as `task plan --family` does."""
    project = locked()
    base = ["--task", TASK, "--dataset", project.dataset_id]
    before = _tree(project.root)
    for args, code in (
        (["--rung", "reranker"], "E_BACKEND_UNAVAILABLE"),
        (["--rung", "no-such-rung"], "E_VALIDATION"),
    ):
        refused = project.run("run", "start", *base, *args)
        assert refused.error_code == code, refused.stdout
        assert _tree(project.root) == before, args

    tool_run = {"task": TASK, "datasets": [project.dataset_id]}
    before = _tree(project.root)
    blocked = _tool(project, "task_run", **tool_run, rung="reranker")
    assert blocked["errors"][0]["code"] == "E_BACKEND_UNAVAILABLE", blocked
    assert _tree(project.root) == before

    pinned = _tool(project, "task_plan", task=TASK, family="reranker")["data"]["rungs"]
    command = project.run("task", "plan", "--task", TASK, "--family", "reranker")
    assert pinned == command.envelope["data"]["rungs"]  # `hardware` holds live memory readings
    assert pinned != _tool(project, "task_plan", task=TASK)["data"]["rungs"]

    for args, rung in (([], "tfidf_logreg"), (["--rung", "majority"], "majority")):
        result = project.run("run", "start", *base, *args)
        assert result.code == 0, result.stdout
        run_dir = project.root / "runs" / result.envelope["run_id"]
        config = json.loads((run_dir / "config.json").read_text(encoding="utf-8"))
        assert (config["serving_rung"], config["backend"]) == (rung, "local-cpu")
        assert config["rungs"][-1] == rung
        assert set(config["rungs"]) >= {"majority", "keyword_rules", "payee_lookup"}
        job = project.run("job", "status", result.envelope["job_id"]).envelope["data"]
        assert (job["run_id"], job["state"]) == (result.envelope["run_id"], "succeeded")

    started = _tool(project, "task_run", **tool_run, rung="payee_lookup")
    assert started["ok"], started
    run_dir = project.root / "runs" / started["run_id"]
    config = json.loads((run_dir / "config.json").read_text(encoding="utf-8"))
    assert (config["serving_rung"], config["rungs"][-1]) == ("payee_lookup", "payee_lookup")
    assert "tfidf_logreg" not in config["rungs"]
    assert (run_dir / "artifacts" / "payee_lookup" / "manifest.json").is_file()
