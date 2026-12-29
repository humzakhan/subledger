"""A composed run end to end. All data is synthetic."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pyarrow.parquet
import pytest

from subledger.api import pipelines as pipelines_module
from subledger.api.improving import _facts  # pyright: ignore[reportPrivateUsage]
from subledger.backends.base import verify_manifest
from subledger.backends.conformance import WORKER_GROUP
from subledger.backends.registry import load_predictor
from subledger.backends.rows import read_rows
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.improve.diagnose import RunFacts
from subledger.jobs.store import JOB_SPEC_FILE
from subledger.scoring import console
from subledger.scoring.models import ScoringFailure
from subledger.scoring.promote import promote
from subledger.storage.project import Project
from subledger.storage.runs import RunStore
from subledger.taskspec.loader import load_task_file
from tests.pipelines.conftest import TASK, LockedProject, document, write_pipeline
from tests.scoring.conftest import FakeTty

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

Composed = Callable[..., tuple[LockedProject, str]]


def _predictions(artifact: Path) -> list[dict[str, object]]:
    path = artifact / "dev_predictions.parquet"
    return pyarrow.parquet.read_table(path).to_pylist()


def test_req_015_01_composed_run_is_scored(
    composed: Composed, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-01: a composed run is evaluated by the scorer as it is."""
    project, run_id = composed()
    run_dir = project.root / "runs" / run_id

    config = json.loads((run_dir / "config.json").read_bytes())
    assert config["serving_rung"] == "chain"
    lock = json.loads((run_dir / "pipeline.lock.json").read_bytes())
    assert lock["pipeline_hash"] == config["pipeline_hash"]
    assert set(lock["steps"]) == set(document()["steps"])
    assert len(lock["steps"]["baselines"]["job_ids"]) == 3
    assert len(lock["steps"]["model"]["job_ids"]) == 1
    dev = json.loads((run_dir / "dev_metrics.json").read_bytes())
    assert [rung["rung"] for rung in dev["rungs"]] == [
        "majority",
        "keyword_rules",
        "payee_lookup",
        "chain",
    ]
    manifest = verify_manifest(run_dir / "artifacts" / "chain")
    assert [member.name for member in manifest.members] == ["model"]

    scored = project.run("eval", "run", "--task", TASK, "--run", run_id)
    assert scored.code == 0, scored.stdout
    report = json.loads((run_dir / "report.json").read_bytes())
    assert report["evidence"] == "smoke"
    assert report["candidate"]["rung"] == "chain"

    shown = console.ConsoleWindow(visible=True, class_name="ConsoleWindowClass")
    monkeypatch.setattr(console, "console_window", lambda: shown)
    with pytest.raises(ScoringFailure, match="smoke evidence"):
        promote(Project.open(project.root), TASK, run_id, tty=FakeTty(f"promote {run_id}\n"))


def test_req_015_02_equals_run_start(locked: Callable[..., LockedProject]) -> None:
    """REQ-015-02: the same labels, confidences and threshold as `run start`."""
    project = locked()
    started = project.root / "runs" / project.start()
    path = write_pipeline(project.root, document(project.dataset_id))
    result = project.run("pipeline", "run", "--file", str(path))
    assert result.code == 0, result.stdout
    composed = project.root / "runs" / result.envelope["data"]["run_id"]

    single = started / "artifacts" / "tfidf_logreg"
    chain = composed / "artifacts" / "chain"
    assert (chain / "decision.json").read_bytes() == (single / "decision.json").read_bytes()
    assert _predictions(chain) == _predictions(single)
    rows = read_rows(composed / "inputs" / "dev.parquet", "category", ["alpha", "bravo"])
    inputs = [row.inputs for row in rows]
    assert load_predictor(chain).predict(inputs) == load_predictor(single).predict(inputs)


def test_req_015_02_the_step_config_and_the_file_seed_reach_the_jobs(
    locked: Callable[..., LockedProject],
) -> None:
    """REQ-015-02: "the same seed and settings" are those of the pipeline file."""
    project = locked()
    content: dict[str, Any] = document(project.dataset_id)
    content["seed"] = 7
    content["steps"]["model"]["config"] = {"c_milli": 5, "n_features_log2": 8}
    result = project.run("pipeline", "run", "--file", str(write_pipeline(project.root, content)))
    assert result.code == 0, result.stdout
    run_dir = project.root / "runs" / result.envelope["data"]["run_id"]

    lock = json.loads((run_dir / "pipeline.lock.json").read_bytes())
    jobs = project.root / ".subledger" / "jobs"
    [job_id] = lock["steps"]["model"]["job_ids"]
    spec = json.loads((jobs / job_id / JOB_SPEC_FILE).read_bytes())
    assert (spec["params"]["c_milli"], spec["params"]["n_features_log2"]) == (5, 8)
    assert spec["seed"] == 7
    assert json.loads((run_dir / "config.json").read_bytes())["seed"] == 7
    assert verify_manifest(run_dir / "artifacts" / "chain").seeds == {"seed": 7}


def test_req_015_01_a_failed_run_is_recorded(
    locked: Callable[..., LockedProject], monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-01: a run that fails keeps its folder and says why in `failed.json`."""
    project = locked()

    def fail(*_: object, **__: object) -> None:
        raise SubledgerError(ErrorCode.E_JOB_FAILED, "Synthetic failure.")

    monkeypatch.setattr(pipelines_module, "execute", fail)
    path = write_pipeline(project.root, document(project.dataset_id))
    result = project.run("pipeline", "run", "--file", str(path))

    assert result.error_code == "E_JOB_FAILED", result.stdout
    [run_dir] = (project.root / "runs").glob("run_*")
    assert json.loads((run_dir / "failed.json").read_bytes()) == {"code": "E_JOB_FAILED"}


def test_req_018_09_a_pipeline_run_is_not_offered_the_lookup(composed: Composed) -> None:
    """REQ-018-09: `run start --rung chain` always fails, so the target check knows that the
    model of a pipeline run is no ladder method."""
    project, run_id = composed()
    opened = Project.open(project.root)
    spec = load_task_file(project.root / "tasks" / TASK / "task.yaml")

    def facts_of(run: str) -> RunFacts:
        return _facts(opened, spec, RunStore(opened).get(run))

    piped = facts_of(run_id)
    assert (piped.model, piped.ladder_model) == ("chain", False)
    assert facts_of(project.start()).ladder_model
    diagnosed = project.run("improve", "diagnose", "--task", TASK, "--run", run_id)
    assert diagnosed.code == 0, diagnosed.stdout
    assert '"rung":"chain"' not in diagnosed.stdout.replace(" ", "")
