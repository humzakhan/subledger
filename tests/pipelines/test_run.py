"""A composed run end to end. All data is synthetic."""

import json
from collections.abc import Callable
from pathlib import Path

import pyarrow.parquet
import pytest

from subledger.backends.base import verify_manifest
from subledger.backends.conformance import WORKER_GROUP
from subledger.backends.registry import load_predictor
from subledger.backends.rows import read_rows
from subledger.scoring import console
from subledger.scoring.models import ScoringFailure
from subledger.scoring.promote import promote
from subledger.storage.project import Project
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
