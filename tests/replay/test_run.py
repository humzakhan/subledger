"""`replay run --resume` gives the report of an uninterrupted replay."""

from typing import Any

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
