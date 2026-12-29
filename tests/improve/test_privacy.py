"""No row content in the result."""

import csv
import datetime as dt
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Final

import pytest

from subledger.api.improving import _without_class_names  # pyright: ignore[reportPrivateUsage]
from subledger.core.privacy import PrivacyClass
from subledger.improve.diagnose import diagnose
from subledger.storage.runs import RunRecord
from subledger.taskspec.loader import load_task_file
from subledger.testing.project import make_project
from tests.cli.conftest import TASK, Cli, LockedProject, write_task
from tests.improve.support import PLANTED, facts
from tests.surfaces.conftest import Serve

# Planted class names: none may leave for a `local_only` task.
CLASSES: Final = ("zzplantedmeals", "zzplantedtravel", "zzplantedrare")
_SHOPS: Final = ("ash", "birch", "cedar", "dune", "elm", "fir", "gale", "holm", "iris", "jade")


def test_req_018_05_planted_row_text_never_appears() -> None:
    result = diagnose(facts())
    assert result.state == "below_target"
    assert result.symptoms
    text = result.model_dump_json()
    assert PLANTED not in text
    assert "ds_0000000000000000" not in "".join(s.model_dump_json() for s in result.symptoms)


def _rows(path: Path) -> Path:
    """A rare class with few train rows, whose dev rows read like another class: the check then
    names it, and the pair it is confused with."""
    meals, travel, rare = CLASSES
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["date", "description", "category"])
        for i in range(400):
            day = (dt.date(2024, 1, 1) + dt.timedelta(days=i)).isoformat()
            label, words = (meals, "lunch") if i % 2 else (travel, "train fare")
            if i < 280 and i % 50 == 0:
                label, words = rare, "odd fee"
            elif 280 <= i < 340 and i % 2:
                label = rare
            writer.writerow([day, f"{words} {_SHOPS[i % 10]} shop", label])
    return path


def _carve(cli: Cli, tmp_path: Path, name: str, privacy_class: str) -> LockedProject:
    root = make_project(tmp_path, name=name).root
    write_task(root, CLASSES, privacy_class)
    result = cli(
        "data", "carve", "--task", TASK, str(_rows(root / "rows.csv")),
        "--provenance", "synthetic", "--project", str(root), "--json",
    )  # fmt: skip
    assert result.code == 0, result.stdout
    return LockedProject(root, result.envelope["data"]["ds_id"], cli, result)


def _names(symptoms: Sequence[dict[str, Any]]) -> list[str]:
    return [str(v) for s in symptoms for k, v in s["measured"].items() if k.startswith("label_")]


def test_req_018_05_local_only_output_names_no_class(
    cli: Cli, serve: Serve, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-018-05, REQ-013-35 and REQ-013-31: `run start`, `run batch` and `improve diagnose`
    name no class of a `local_only` task, on the CLI in both modes and over MCP."""
    # The same rows of a task that may be named: the check does name the planted classes.
    opened = _carve(cli, tmp_path, "open", "public")
    control = opened.run("run", "start", "--task", TASK, "--dataset", opened.dataset_id)
    assert control.code == 0, control.stdout
    assert CLASSES[2] in _names(control.envelope["data"]["improve"]["symptoms"])

    project = _carve(cli, tmp_path, "closed", "local_only")
    batch = project.root / "batch.yaml"
    batch.write_text("runs: [{rung: tfidf_logreg}]", "utf-8")
    on_task = ("--task", TASK, "--project", str(project.root))
    start = ("run", "start", "--dataset", project.dataset_id, *on_task)
    batched = ("run", "batch", "--dataset", project.dataset_id, "--file", str(batch), *on_task)

    started = cli(*start, "--json")
    assert started.code == 0, started.stdout
    run_id = started.envelope["data"]["run_id"]
    diagnosed = ("improve", "diagnose", "--run", run_id, *on_task)
    outputs = [started, cli(*start), cli(*batched, "--json"), cli(*batched)]
    outputs += [cli(*diagnosed, "--json"), cli(*diagnosed)]
    for output in outputs:
        assert output.code == 0, output.stdout
        assert "zzplanted" not in output.stdout + output.stderr
    seen = started.envelope["data"]["improve"]["symptoms"]
    assert {s["id"] for s in seen} >= {"confused_pair", "rare_label"}  # the counts stay

    server = serve("--profile", "research", cwd=project.root)
    server.request("tools/list")
    datasets = [project.dataset_id]
    replies = [
        server.call("task_run", {"task": TASK, "datasets": datasets}),
        server.call("task_batch", {"task": TASK, "datasets": datasets, "file": str(batch)}),
        server.call("improve_diagnose", {"task": TASK, "run": run_id}),
    ]
    for reply in replies:
        assert reply["ok"], reply
    assert "rare_label" in json.dumps(replies)
    server.close()
    assert "zzplanted" not in "".join(server.lines)

    # The stricter class counts: a run trained as `local_only` under a task relaxed since.
    spec = load_task_file(opened.root / "tasks" / TASK / "task.yaml")
    assert spec.privacy.privacy_class is PrivacyClass.PUBLIC
    named = diagnose(facts(train_labels={"a": 100, "b": 100, "c": 3}))
    assert any(k.startswith("label_") for s in named.symptoms for k in s.measured)
    stored = RunRecord("run_1", TASK, {"privacy_class": "local_only"}, None, "", tmp_path)
    kept = _without_class_names(named, spec, stored)
    assert not any(k.startswith("label_") for s in kept.symptoms for k in s.measured)
