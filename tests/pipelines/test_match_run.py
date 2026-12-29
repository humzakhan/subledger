"""Match pipelines end to end: run, score and predict. All data is synthetic."""

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import pytest
import yaml

from subledger.backends.base import verify_manifest
from subledger.backends.conformance import WORKER_GROUP
from subledger.core.types import JsonValue
from subledger.pipelines import executor as executor_module
from subledger.pipelines.types import Table
from subledger.testing.project import make_project
from tests.cli.conftest import Cli, LockedProject, cli
from tools.synth_match import generate_records, render_csv

__all__ = ["EXAMPLES", "MATCH_TASK", "cli", "example", "match_project", "run_pipeline"]

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

MATCH_TASK = "match-transfers"
EXAMPLES = Path(__file__).parents[2] / "tasks" / "examples" / MATCH_TASK


def match_project(
    cli: Cli, tmp_path: Path, privacy_class: str = "local_only", max_error: str = "0.05"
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
    task.write_text(text, "utf-8")
    source = tmp_path / "cases.csv"
    source.write_bytes(render_csv(generate_records()))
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
