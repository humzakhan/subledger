"""A replay reads no holdout and its run is never scored or served (REQ-016-04, REQ-016-05)."""

from collections.abc import Callable
from pathlib import Path

import pytest

from subledger.api.evaluation import compare_eval, read_eval, run_eval
from subledger.api.model import promote_model
from subledger.api.models import (
    EvalCompareRequest,
    EvalReportRequest,
    EvalRunRequest,
    ModelPromoteRequest,
)
from subledger.api.predict import PredictRequest, run_predict
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.storage.parquet import read_parquet
from subledger.storage.project import Project
from subledger.storage.runs import RunStore
from tests.cli.conftest import TASK, LockedProject, cli, locked
from tests.replay.conftest import HOLDOUT_MARKER

__all__ = ["cli", "locked"]  # fixtures


def test_req_016_05_replay_cannot_be_scored_or_served(
    locked: Callable[..., LockedProject], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("SUBLEDGER_AGENT", raising=False)
    root = locked().root
    project = Project.open(root)
    record = RunStore(project).create(
        TASK, {"task": TASK, "purpose": "replay", "serving_rung": "replay"}, None
    )
    run = record.run_id
    before = project.protected().holdout_state(TASK)
    file = root / "reference.csv"
    calls: list[Callable[[], object]] = [
        lambda: run_eval(EvalRunRequest(project=root, task=TASK, run=run)),
        lambda: compare_eval(
            EvalCompareRequest(
                project=root,
                task=TASK,
                run=run,
                file=file,
                mapping_file=file,
                split="dev",
                label_column="label",
                accepted_column="accepted",
            )
        ),
        lambda: read_eval(EvalReportRequest(project=root, run=run)),
        lambda: promote_model(ModelPromoteRequest(project=root, task=TASK, run=run)),
        lambda: run_predict(PredictRequest(project=root, task=TASK, run=run, input="{}")),
    ]

    for call in calls:
        with pytest.raises(SubledgerError) as caught:
            call()
        assert caught.value.code is ErrorCode.E_VALIDATION
        assert "cannot be scored, promoted or used to predict" in str(caught.value)

    assert project.protected().holdout_state(TASK) == before


def test_req_016_04_no_holdout_access(months_project: LockedProject) -> None:
    root = months_project.root
    project = Project.open(root)
    before = project.protected().holdout_state(TASK)
    result = months_project.run(
        "replay", "run", "--task", TASK, "--dataset", months_project.dataset_id,
        "--file", str(root / "candidates.yaml"), "--windows", "3", "--confirm-months", "1",
    )  # fmt: skip
    assert result.code == 0, result.stdout

    [rows_file] = Path(root / "data").glob("*/*/rows.parquet")
    visible = {
        row["row_id"]
        for row in read_parquet(rows_file, ["row_id", "split"]).rows
        if row["split"] in ("train", "dev")
    }
    run_dir = RunStore(project).get(result.envelope["data"]["run_id"]).run_dir
    predicted = read_parquet(run_dir / "replay" / "predictions.parquet", ["row_id"]).rows
    assert predicted
    assert {row["row_id"] for row in predicted} <= visible
    assert HOLDOUT_MARKER not in result.stdout
    assert " memo " not in result.stdout  # counts and ids only
    assert not list((run_dir / "replay" / "work").glob("*"))  # no row or model file is left
    assert not (run_dir / "artifacts").exists()
    assert project.protected().holdout_state(TASK) == before
