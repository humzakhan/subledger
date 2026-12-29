"""Match pipelines end to end: run, score and predict. All data is synthetic."""

import json
from collections.abc import Callable, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

import pyarrow.parquet
import pytest
import yaml

from subledger.backends.base import verify_manifest
from subledger.backends.conformance import WORKER_GROUP
from subledger.core.types import JsonValue
from subledger.pipelines import executor as executor_module
from subledger.pipelines.types import Table
from subledger.storage.project import Project
from subledger.testing.project import make_project
from tests.cli.conftest import Cli, LockedProject, cli
from tools.synth_match import generate_records, render_csv
from tools.synth_match.generator import SyntheticRecord

__all__ = ["EXAMPLES", "MATCH_TASK", "cli", "example", "match_project", "run_pipeline"]

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

MATCH_TASK = "match-transfers"
EXAMPLES = Path(__file__).parents[2] / "tasks" / "examples" / MATCH_TASK


def match_project(  # noqa: PLR0913 - one keyword per setting a test varies
    cli: Cli,
    tmp_path: Path,
    privacy_class: str = "local_only",
    max_error: str = "0.05",
    *,
    records: list[SyntheticRecord] | None = None,
    required: str = "[date, account, description, amount]",
) -> LockedProject:
    """A project with the example task and synthetic cases, its holdout carved and locked."""
    root = make_project(tmp_path, name="demo").root
    text = (EXAMPLES / "task.yaml").read_text("utf-8")
    assert text.count("class: local_only") == 1
    task = root / "tasks" / MATCH_TASK / "task.yaml"
    task.parent.mkdir(parents=True)
    text = text.replace("class: local_only", f"class: {privacy_class}")
    assert text.count("max_accepted_error: 0.05") == 1
    text = text.replace("max_accepted_error: 0.05", f"max_accepted_error: {max_error}")
    assert text.count("required: [date, account, description, amount]") == 1
    text = text.replace("required: [date, account, description, amount]", f"required: {required}")
    task.write_text(text, "utf-8")
    source = tmp_path / "cases.csv"
    source.write_bytes(render_csv(generate_records() if records is None else records))
    carve = cli(
        "data", "carve", "--task", MATCH_TASK, str(source), "--provenance", "synthetic",
        "--project", str(root), "--json",
    )  # fmt: skip
    assert carve.code == 0, carve.stdout
    return LockedProject(root, carve.envelope["data"]["ds_id"], cli, carve)


def example(name: str, dataset_id: str) -> dict[str, Any]:
    """One example pipeline file, pointed at the dataset of this test."""
    document = yaml.safe_load((EXAMPLES / name).read_text("utf-8"))
    document["steps"]["rows"]["config"]["datasets"] = [dataset_id]
    return document


def run_pipeline(project: LockedProject, name: str) -> Path:
    path = project.root / name
    path.write_text(yaml.safe_dump(example(name, project.dataset_id), sort_keys=False), "utf-8")
    result = project.run("pipeline", "run", "--file", str(path))
    assert result.code == 0, result.stdout
    return project.root / "runs" / result.envelope["data"]["run_id"]


def test_req_015_21_match_chain_is_scored(
    cli: Cli, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-21: The Match blocks MUST compose into a chain that `eval.run` scores on synthetic
    data, once with `score.date_gap@1` and once with `train.pair_logreg@1`."""
    applied: list[Table] = []
    real: Callable[..., dict[str, object]] = executor_module._apply  # pyright: ignore[reportPrivateUsage] - what an apply port is given

    def spy(step: object, inputs: Mapping[str, object], config: object) -> dict[str, object]:
        applied.extend(value for value in inputs.values() if isinstance(value, Table))
        return real(step, inputs, config)

    monkeypatch.setattr(executor_module, "_apply", spy)
    project = match_project(cli, tmp_path)

    for name in ("pipeline-date-gap.yaml", "pipeline-pair-logreg.yaml"):
        run_dir = run_pipeline(project, name)
        config = json.loads((run_dir / "config.json").read_bytes())
        assert (config["serving_rung"], config["recipe_id"]) == ("chain", "match/v1")
        assert verify_manifest(run_dir / "artifacts" / "chain").output_kind == "links"
        dev = json.loads((run_dir / "dev_metrics.json").read_bytes())["rungs"]
        assert [rung["rung"] for rung in dev] == ["no_link", "exact_rule", "chain"]
        assert dev[0]["dev_correct"] == 0 < dev[1]["dev_correct"]  # no_link, exact_rule
        artifacts = run_dir / "artifacts"  # SPEC-015 section 1.4: a training step, by its name
        trained = {"model"} if name == "pipeline-pair-logreg.yaml" else set[str]()
        assert {path.name for path in artifacts.iterdir()} == {"no_link", "exact_rule", "chain"} | (
            trained
        )
        members = artifacts / "chain" / "members"
        assert {path.name for path in members.glob("*")} == trained
        if name == "pipeline-pair-logreg.yaml":
            assert dev[2]["dev_correct"] > 0

        scored = project.run("eval", "run", "--task", MATCH_TASK, "--run", run_dir.name)
        # exit 4 is a failed gate: the run was scored, and these models need not pass it
        assert scored.code in (0, 4), scored.stdout
        report = json.loads((run_dir / "report.json").read_bytes())
        assert (report["evidence"], report["candidate"]["rung"]) == ("smoke", "chain")

    # No apply port of either run was given a label: not the case's links, not a match flag.
    records = [record for table in applied for record in table.records]
    assert records
    assert {record.label for record in records} == {None}
    seen: list[JsonValue] = []
    for record in records:
        pairs = record.values.get("pairs", [])
        assert isinstance(pairs, list)
        seen.extend(pairs)
        assert "links" not in record.values or "confidences" in record.values
    assert seen
    assert not [item for item in seen if isinstance(item, dict) and "match" in item]

    # No link in the train period: every training pair is "no", and the failed job says so.
    (tmp_path / "one_class").mkdir()
    unlinked = [
        replace(r, link_id="none") if int(r.case_id.removeprefix("case-")) <= 150 else r
        for r in generate_records()
    ]
    lone = match_project(cli, tmp_path / "one_class", records=unlinked)
    path = lone.root / "one_class.yaml"
    document = example("pipeline-pair-logreg.yaml", lone.dataset_id)
    path.write_text(yaml.safe_dump(document, sort_keys=False), "utf-8")
    failed = lone.run("pipeline", "run", "--file", str(path))
    assert failed.code != 0, failed.stdout
    assert "one_class_train" in failed.stdout, failed.stdout


def _case(case_id: str, *amounts: tuple[str, str, int]) -> dict[str, object]:
    return {
        "case_id": case_id,
        "records": [
            {
                "record_id": record_id,
                "date": day,
                "account": "quillmoor operating",
                "description": "online transfer",
                "amount": {"amount_minor": minor, "currency": "USD"},
            }
            for record_id, day, minor in amounts
        ],
    }


@pytest.mark.parametrize("privacy_class", ["local_only", "public"])
def test_req_015_23_predict_returns_links(cli: Cli, tmp_path: Path, privacy_class: str) -> None:
    """REQ-015-23: `predict run` on a Match task MUST return links with `needs_review`, and only a
    reference for a `local_only` task."""
    # date gap alone is wrong too often for 0.05 here; the test needs some accepted links
    project = match_project(cli, tmp_path, privacy_class, max_error="0.2")
    run_id = run_pipeline(project, "pipeline-date-gap.yaml").name
    day = "2026-03-02"
    clear = _case("clear", ("a", day, -5000), ("b", day, 5000))
    tie = _case("tie", ("c", day, -700), ("d", day, 700), ("e", day, 700))

    result = project.run(
        "predict", "run", "--task", MATCH_TASK, "--run", run_id,
        "--input", json.dumps([clear, tie]),
    )  # fmt: skip

    assert result.error_code == "E_NEEDS_REVIEW", result.stdout
    data = result.envelope["data"]
    if privacy_class == "local_only":
        assert (data["n_items"], data["n_needs_review"]) == (2, 1)
        assert data["result_ref"]
        assert "items" not in data
        assert "record_id" not in result.stdout
        assert "case_id" not in result.stdout
        return
    assert data["items"] == [
        {"case_id": "clear", "links": [["a", "b"]], "review": [], "needs_review": False},
        {"case_id": "tie", "links": [], "review": [["c", "d"], ["c", "e"]], "needs_review": True},
    ]


def _blanked(records: list[SyntheticRecord]) -> list[SyntheticRecord]:
    """In every other case one record loses its amount or its description, by turns."""
    found: list[SyntheticRecord] = []
    for record in records:
        first = not found or found[-1].case_id != record.case_id
        kind = int(record.case_id.removeprefix("case-")) % 4
        if first and kind == 1:
            found.append(replace(record, amount=""))
        elif first and kind == 3:
            found.append(replace(record, description=""))
        else:
            found.append(record)
    return found


def _evaluations(root: Path) -> list[str]:
    db = Project.open(root).protected().connect()
    try:
        return [str(row[0]) for row in db.execute("SELECT run_id FROM holdout_evals").fetchall()]
    finally:
        db.close()


def test_req_015_22_blank_fields_stay_unlinked(cli: Cli, tmp_path: Path) -> None:
    """REQ-015-22: A record with a missing amount, currency or date MUST stay unlinked and MUST
    NOT stop the run or its evaluation."""
    # the newest cases are the holdout, so every split holds blanks
    records = _blanked(generate_records())
    project = match_project(
        cli, tmp_path, "public", max_error="0.2", records=records, required="[account]"
    )
    run_dir = run_pipeline(project, "pipeline-pair-logreg.yaml")

    blank = {r.record_id for r in records if not r.amount}
    for split in ("train", "dev"):
        rows = pyarrow.parquet.read_table(run_dir / "inputs" / f"{split}.parquet").to_pylist()
        seen = [rec for row in rows for rec in json.loads(row["input_json"])["records"]]
        assert any("amount" not in rec for rec in seen)
        assert any("description" not in rec for rec in seen)
    pairs = pyarrow.parquet.read_table(run_dir / "steps" / "pairs" / "pairs.parquet").to_pylist()
    assert pairs
    assert not blank & {str(row[side]) for row in pairs for side in ("first", "second")}

    scored = project.run("eval", "run", "--task", MATCH_TASK, "--run", run_dir.name)
    assert scored.code in (0, 4), scored.stdout
    assert (run_dir / "report.json").is_file()
    assert _evaluations(project.root) == [run_dir.name]

    case = _case("blanks", ("a", "2026-03-02", -5000), ("b", "2026-03-02", 5000))
    listed = case["records"]
    assert isinstance(listed, list)
    money = {"amount_minor": 5000, "currency": "USD"}
    listed.append({"record_id": "no_date", "account": "x", "amount": money})
    listed.append({"record_id": "no_amount", "account": "x", "date": "2026-03-02"})
    result = project.run(
        "predict", "run", "--task", MATCH_TASK, "--run", run_dir.name,
        "--input", json.dumps([case]),
    )  # fmt: skip
    assert result.error_code in (None, "E_NEEDS_REVIEW"), result.stdout
    [item] = result.envelope["data"]["items"]
    assert item["links"] + item["review"] == [["a", "b"]]


def test_req_013_46_match_task_batch_is_refused(cli: Cli, tmp_path: Path) -> None:
    """REQ-013-46: `run batch` refuses a Match task as `run start` does, and makes no run."""
    project = match_project(cli, tmp_path)
    where = ("--task", MATCH_TASK, "--dataset", project.dataset_id)
    batch = tmp_path / "batch.yaml"
    batch.write_text("runs: [{}, {seed: 7, lookup_first: true}]", "utf-8")

    started = project.run("run", "start", *where)
    batched = project.run("run", "batch", *where, "--file", str(batch))

    assert started.error_code == batched.error_code == "E_SHAPE_NOT_IMPLEMENTED"
    runs = batched.envelope["data"]["runs"]
    assert [(run["state"], run["error_code"], run["run_id"]) for run in runs] == [
        ("failed", "E_SHAPE_NOT_IMPLEMENTED", None)
    ] * 2
    assert not list((project.root / "runs").glob("run_*"))


def test_req_007_47_match_task_is_not_compared(cli: Cli, tmp_path: Path) -> None:
    """REQ-007-47: `eval compare` on a Match task is refused before the file is opened."""
    project = match_project(cli, tmp_path)

    result = project.run(
        "eval", "compare", str(tmp_path / "no_such_file.csv"), "--task", MATCH_TASK,
        "--run", "run_0000000000000000", "--split", "holdout",
        "--label-column", "old", "--accepted-column", "filed",
    )  # fmt: skip

    assert result.error_code == "E_SHAPE_NOT_IMPLEMENTED", result.stdout


def test_req_016_05_match_replay_record_is_not_scored_or_served(cli: Cli, tmp_path: Path) -> None:
    """REQ-016-05: the Match paths refuse a run marked as a replay, before any charge."""
    project = match_project(cli, tmp_path)
    run_dir = run_pipeline(project, "pipeline-date-gap.yaml")
    path = run_dir / "config.json"
    config = json.loads(path.read_bytes())
    path.write_text(json.dumps({**config, "purpose": "replay"}), "utf-8")
    on_run = ("--task", MATCH_TASK, "--run", run_dir.name)
    case = _case("clear", ("a", "2026-03-02", -5000), ("b", "2026-03-02", 5000))

    for command in (
        ("eval", "run", *on_run),
        ("eval", "report", "--run", run_dir.name),
        ("model", "promote", *on_run),
        ("predict", "run", *on_run, "--input", json.dumps([case])),
    ):
        refused = project.run(*command)
        assert refused.error_code == "E_VALIDATION", refused.stdout
        assert "cannot be scored, promoted or used to predict" in refused.stdout
    assert _evaluations(project.root) == []


def test_req_004_04_match_task_has_no_replay_improve_or_plan(cli: Cli, tmp_path: Path) -> None:
    """REQ-004-04: replay, `improve diagnose` and the planner need a recipe, so a Match task is
    refused by each."""
    project = match_project(cli, tmp_path)
    run_id = run_pipeline(project, "pipeline-date-gap.yaml").name
    batch = tmp_path / "replay.yaml"
    batch.write_text("runs: [{}]", "utf-8")

    for command in (
        ("replay", "run", "--task", MATCH_TASK, "--dataset", project.dataset_id,
         "--file", str(batch)),
        ("improve", "diagnose", "--task", MATCH_TASK, "--run", run_id),
        ("task", "plan", "--task", MATCH_TASK),
    ):  # fmt: skip
        refused = project.run(*command)
        assert refused.error_code == "E_SHAPE_NOT_IMPLEMENTED", refused.stdout
    # A replay refuses the task before it reads the candidate file: there is none here.
    unread = project.run(
        "replay", "run", "--task", MATCH_TASK, "--dataset", project.dataset_id,
        "--file", str(tmp_path / "missing.yaml"),
    )  # fmt: skip
    assert unread.error_code == "E_SHAPE_NOT_IMPLEMENTED", unread.stdout
    assert [path.name for path in (project.root / "runs").glob("run_*")] == [run_id]
