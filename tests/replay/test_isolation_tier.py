"""Synthetic acceptance for the isolation tier that a replay names. No GPU or model weights."""

import json
from pathlib import Path

import pytest

from subledger.api import context, replay
from subledger.api.replay_prediction_evidence import ReplayEvidenceCapture
from subledger.storage.parquet import read_parquet
from subledger.storage.project import Project
from subledger.storage.runs import RunStore
from tests.cli.conftest import TASK, LockedProject
from tests.replay.test_embedding_benchmark import (
    _REFERENCE,  # pyright: ignore[reportPrivateUsage]
    _write,  # pyright: ignore[reportPrivateUsage]
)
from tests.replay.test_rerank_confidence import (
    _BASELINE,  # pyright: ignore[reportPrivateUsage]
    _FITTED,  # pyright: ignore[reportPrivateUsage]
    _OPTION,  # pyright: ignore[reportPrivateUsage]
    _replay_doubles,  # pyright: ignore[reportPrivateUsage]
)


def _sealed_copy(root: Path) -> Path:
    """The sealed source copy of the synthetic carve. Only this fixture touches it."""
    store = Project.open(root).protected()
    record = store.carve_record(TASK)
    assert record is not None
    return store.root / "sealed" / TASK / record.source_name


def test_req_016_76_names_the_bound_tier(
    months_project: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Replay MUST read the isolation tier once after the binding check and MUST name that tier
    in its local summaries and captured evidence."""
    project = months_project
    _replay_doubles(monkeypatch, [])()
    read: list[str] = []

    def counted(opened: Project, task: str) -> str:
        read.append(task)
        return context.isolation_tier(opened, task)

    monkeypatch.setattr(replay, "isolation_tier", counted, raising=False)
    frozen = Project.open(project.root).protected().holdout_state(TASK).frozen
    assert frozen is not None
    request = replay.ReplayRunRequest(
        project=project.root,
        task=TASK,
        dataset=[project.dataset_id],
        file=project.root / "candidates.yaml",
        windows=2,
        confirm_months=1,
    )
    sealed = _sealed_copy(project.root)
    predicted: list[object] = []
    for state, tier in (("sealed", "T1"), ("altered", "T0"), ("missing", "T0")):
        if state == "altered":
            sealed.write_bytes(sealed.read_bytes() + b"synthetic change\n")
        elif state == "missing":
            sealed.unlink()

        read.clear()
        _write(project, _REFERENCE, _BASELINE, _FITTED + _OPTION)
        found = replay.run_replay(request)
        assert found.run_id is not None
        folder = RunStore(Project.open(project.root)).get(found.run_id).run_dir / "replay"
        status = json.loads((folder / "rerank_confidence.json").read_bytes())
        assert (status["isolation_tier"], status["scorer_code_hash"]) == (tier, frozen.scorer_hash)
        assert read == [TASK], state
        predicted.append(read_parquet(folder / "predictions.parquet").rows)

        read.clear()
        _write(project, _REFERENCE, _BASELINE)
        capture = ReplayEvidenceCapture(2)
        replay.run_replay(request, evidence=capture)
        assert capture.result is not None
        assert capture.result.isolation_tier == tier
        assert capture.result.scorer_code_hash == frozen.scorer_hash
        assert read == [TASK], state
    assert predicted[0] == predicted[1] == predicted[2]
