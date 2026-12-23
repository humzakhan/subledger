"""`task new`: the first step of the intake (SPEC-013 section 1.11). All data is synthetic."""

from pathlib import Path

from subledger.api.registry import COMMANDS
from subledger.taskspec.loader import load_task_file
from subledger.testing.project import make_project


def test_req_013_43_task_new_never_carves(cli, tmp_path: Path) -> None:
    """REQ-013-43: `task new` MUST write `tasks/<name>/task.yaml` from a recipe or from a custom
    Classify description, MUST NOT carve or lock anything, and its help and result MUST say that
    the owner approves the file by running `data carve` at a terminal."""
    root = make_project(tmp_path, name="new").root
    tail = ["--project", str(root), "--json"]
    custom = [
        *("--name", "expense-kind", "--description", "Tag a synthetic expense."),
        *("--label", "meals", "--label", "travel"),
    ]
    for args, name in (
        (["--recipe", "business-or-personal"], "business-or-personal"),
        (custom, "expense-kind"),
    ):
        result = cli("task", "new", *args, *tail)
        assert result.code == 0, result.stdout
        data = result.envelope["data"]
        assert data["path"] == f"tasks/{name}/task.yaml"
        assert "owner approves" in data["next_step"]
        assert "`data carve` at a terminal" in data["next_step"]
        assert load_task_file(root / data["path"]).name == name
    assert load_task_file(root / "tasks" / "expense-kind" / "task.yaml").shape_config["labels"] == [
        "meals",
        "travel",
    ]
    assert not list(root.glob("data/**/*"))
    planned = cli("task", "plan", "--task", "expense-kind", *tail)
    assert planned.error_code == "E_HOLDOUT_NOT_LOCKED", planned.stdout

    (help_text,) = [c.summary for c in COMMANDS if c.path == ["task", "new"]]
    assert "owner approves" in help_text
    assert "`data carve` at a terminal" in help_text
    both = [*custom, "--recipe", "business-or-personal"]
    for args in ([], ["--name", "only-a-name"], ["--recipe", "no-such-recipe"], both):
        assert cli("task", "new", *args, *tail).error_code == "E_VALIDATION", args
