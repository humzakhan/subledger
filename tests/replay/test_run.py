"""`replay run --resume` gives the report of an uninterrupted replay."""

import json
from typing import Any

import pytest

from subledger.api import replay
from subledger.data.models import MaterializedSets
from subledger.storage.parquet import read_parquet
from subledger.storage.project import Project
from subledger.storage.runs import RunStore
from tests.cli.conftest import TASK, LockedProject


def _replay(locked: LockedProject, *more: str) -> dict[str, Any]:
    result = locked.run(
        "replay", "run", "--task", TASK, "--dataset", locked.dataset_id,
        "--file", str(locked.root / "candidates.yaml"), "--windows", "3",
        "--confirm-months", "1", *more,
    )  # fmt: skip
    assert result.code == 0, result.stdout
    return result.envelope["data"]


def test_replay_resume_gives_the_same_report(months_project: LockedProject) -> None:
    first = _replay(months_project)
    assert first["failures"] == []
    assert [len(entry["windows"]) for entry in first["entries"]] == [3, 3]

    record = RunStore(Project.open(months_project.root)).get(first["run_id"])
    folder = record.run_dir / "replay"
    (folder / "report.json").unlink()  # as if it stopped before the end
    sorted((folder / "windows").glob("*.parquet"))[-1].unlink()

    assert _replay(months_project, "--resume", first["run_id"]) == first
    shown = months_project.run("replay", "show", "--run", first["run_id"])
    assert shown.envelope["data"] == first

    changed = months_project.run(
        "replay", "run", "--task", TASK, "--dataset", months_project.dataset_id,
        "--file", str(months_project.root / "candidates.yaml"), "--windows", "2",
        "--resume", first["run_id"],
    )  # fmt: skip
    assert changed.error_code == "E_VALIDATION"


def test_replay_trains_only_on_earlier_months(
    months_project: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[str] = []
    train_steps = replay.train_steps

    def spy(ready: Any, record: Any, steps: Any, sets: MaterializedSets, artifacts: Any) -> Any:
        month = sets.train_path.parent.parent.name.split("-", 1)[1]  # work/e1-2024-02/inputs
        for path in (sets.train_path, sets.dev_path):
            rows = read_parquet(path, ["input_json"]).rows
            assert rows
            assert all(json.loads(row["input_json"])["date"][:7] < month for row in rows)
        seen.append(month)
        return train_steps(ready, record, steps, sets, artifacts)

    monkeypatch.setattr(replay, "train_steps", spy)
    data = _replay(months_project)
    assert seen == data["months"] * 2
