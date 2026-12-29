"""`run start --lookup-first`, `run batch` and `eval compare` on a SYNTHETIC project."""

import csv
import datetime as dt
import json
from collections.abc import Callable
from pathlib import Path

import pytest

from subledger.backends.base import verify_manifest
from subledger.backends.conformance import WORKER_GROUP
from subledger.backends.predictions import DEV_PREDICTIONS_FILE, read_dev_predictions
from subledger.testing.project import make_project
from tests.cli.conftest import TASK, Cli, LockedProject, write_csv, write_task

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)

_SHOPS = ("ash", "birch", "cedar", "dune", "elm", "fir", "gale", "holm", "iris", "jade")
_LABELS = ("alpha", "bravo")


def _with_new_payees(cli: Cli, tmp_path: Path) -> LockedProject:
    """Every second row after day 280 has a payee that train never saw; its text still tells."""
    root = make_project(tmp_path).root
    write_task(root, _LABELS, "local_only")
    source = tmp_path / "rows.csv"
    with source.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["date", "description", "category"])
        for i in range(400):
            label = _LABELS[i // 10 % 2]
            shop = _SHOPS[i % 10]
            letters = "".join("abcdefghij"[int(digit)] for digit in str(i))
            new = f" {letters}" if i >= 280 and i % 2 else ""
            day = dt.date(2024, 1, 1) + dt.timedelta(days=i)
            writer.writerow([day.isoformat(), f"{label} {shop}{new}", label])
    result = cli(
        "data", "carve", "--task", TASK, str(source), "--provenance", "synthetic",
        "--project", str(root), "--json",
    )  # fmt: skip
    assert result.code == 0, result.stdout
    return LockedProject(root, result.envelope["data"]["ds_id"], cli, result)


def test_req_009_40_lookup_first_artifact(cli: Cli, tmp_path: Path) -> None:
    """REQ-009-40: the lookup answers where its own threshold accepts, the model elsewhere, under
    one dev threshold; a changed member is refused; a baseline cannot be the model."""
    project = _with_new_payees(cli, tmp_path)
    start = ("run", "start", "--task", TASK, "--dataset", project.dataset_id, "--lookup-first")
    refused = project.run(*start, "--rung", "payee_lookup")
    assert refused.error_code == "E_VALIDATION"
    assert not list((project.root / "runs").glob("run_*"))

    result = project.run(*start)
    assert result.code == 0, result.stdout
    data = result.envelope["data"]
    rungs = {item["rung"]: item for item in data["rungs"]}
    assert data["rungs"][-1]["rung"] == "lookup_first"
    assert rungs["lookup_first"]["n_accepted"] > rungs["payee_lookup"]["n_accepted"] > 0

    artifacts = project.root / "runs" / data["run_id"] / "artifacts"
    lookup, model, joined = (
        {p.row_id: p for p in read_dev_predictions(artifacts / name / DEV_PREDICTIONS_FILE)}
        for name in ("payee_lookup", "tfidf_logreg", "lookup_first")
    )
    sure_at = rungs["payee_lookup"]["threshold"]
    sure = {row_id for row_id, p in lookup.items() if p.confidence >= sure_at}
    assert 0 < len(sure) < len(joined)
    for row_id, answer in joined.items():
        if row_id in sure:
            assert (answer.label, answer.confidence) == (lookup[row_id].label, 1.0)
        else:
            assert answer == model[row_id]

    frozen = verify_manifest(artifacts / "lookup_first")
    assert (frozen.predictor, frozen.output_kind, frozen.members) == ("lookup-first", "label", [])

    inputs = tmp_path / "in.json"
    inputs.write_text(
        json.dumps([{"date": "2026-01-01", "description": f"alpha {s}"} for s in ("ash", "zed")]),
        encoding="utf-8",
    )
    predict = ("predict", "run", "--task", TASK, "--run", data["run_id"], "--file", str(inputs))
    assert project.run(*predict).envelope["data"]["rung"] == "lookup_first"
    scored = project.run("eval", "run", "--task", TASK, "--run", data["run_id"])
    assert scored.error_code in (None, "E_GATE_FAILED")
    report = json.loads((artifacts.parent / "report.json").read_text("utf-8"))
    assert report["candidate"]["rung"] == report["lineage"]["method"] == "lookup_first"

    manifest = artifacts / "tfidf_logreg" / "manifest.json"
    manifest.write_bytes(manifest.read_bytes() + b"\n")
    assert project.run(*predict).error_code == "E_VALIDATION"


def test_req_013_46_run_batch(
    locked: Callable[..., LockedProject], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-013-46: the runs go one after another, a failed one does not stop the next, and a file
    with any bad item starts nothing."""
    project = locked()
    batch = tmp_path / "batch.yaml"
    command = ("run", "batch", "--task", TASK, "--dataset", project.dataset_id)
    for text in ("runs: []", "runs: [{rung: tfidf_logreg, sede: 1}]", "- 1", "runs: [{seed: 1.5}]"):
        batch.write_text(text, encoding="utf-8")
        assert project.run(*command, "--file", str(batch)).error_code == "E_VALIDATION"
    assert not list((project.root / "runs").glob("run_*"))

    batch.write_text(
        "runs:\n- {rung: no_such_rung}\n- {params: {c_milli: 500}, seed: 7, lookup_first: true}\n",
        encoding="utf-8",
    )
    result = project.run(*command, "--file", str(batch))
    assert result.code != 0
    data = result.envelope["data"]
    first, second = data["runs"]
    assert (data["n_failed"], first["state"], first["run_id"]) == (1, "failed", None)
    assert result.error_code == first["error_code"]
    assert (second["state"], second["served"]["rung"]) == ("succeeded", "lookup_first")
    config = json.loads(
        (project.root / "runs" / second["run_id"] / "config.json").read_text("utf-8")
    )
    assert (config["seed"], config["params"]) == (7, {"c_milli": 500})

    def broken(_request: object) -> None:
        raise RuntimeError("sentinel row text")

    monkeypatch.setattr("subledger.api.batch.start_run", broken)
    result = project.run(*command, "--file", str(batch))
    assert [run["error_code"] for run in result.envelope["data"]["runs"]] == ["E_INTERNAL"] * 2
    assert "sentinel" not in result.stdout + result.stderr


def test_req_013_47_eval_compare(
    locked: Callable[..., LockedProject], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-013-47: the file is matched to the rows of the split through the import pipeline, an
    agent session is refused, and no class name or row text is printed."""
    project = locked(labels=("sentinelalpha", "sentinelbravo"))
    run_id = project.start()
    source = tmp_path / "again.csv"
    write_csv(source, ("sentinelalpha", "sentinelbravo"))
    with source.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    def answers(name: str, filed: str = "false", keep: int = 400) -> Path:
        path = tmp_path / f"{name}.jsonl"
        given = [{**row, "old": row["category"], "filed": filed} for row in rows[-keep:]]
        path.write_text("\n".join(json.dumps(row) for row in given), encoding="utf-8")
        return path

    def compare(path: Path, split: str, column: str = "old"):
        return project.run(
            "eval", "compare", str(path), "--task", TASK, "--run", run_id, "--split", split,
            "--label-column", column, "--accepted-column", "filed",
        )  # fmt: skip

    whole = answers("whole")
    dev = compare(whole, "dev")
    assert dev.code == 0, dev.stdout
    assert dev.envelope["data"]["beats_reference"] is True
    assert dev.envelope["data"]["all_rows"]["reference"]["accuracy"]["value"] == 1.0
    for path, column in ((answers("odd", "maybe"), "old"), (whole, "none"), (whole, "date")):
        expected = None if column == "date" else "E_VALIDATION"
        assert compare(path, "dev", column).error_code == expected
    assert compare(answers("short", keep=61), "dev").error_code == "E_VALIDATION"

    assert compare(whole, "holdout").error_code == "E_VALIDATION"  # no `eval run` yet
    project.run("eval", "run", "--task", TASK, "--run", run_id)
    held = compare(answers("newest", "True", keep=60), "holdout")
    assert held.code == 0, held.stdout
    assert held.envelope["data"]["evidence"] == "smoke"
    assert held.envelope["data"]["all_rows"]["reference"]["coverage"]["value"] == 1.0
    assert "sentinel" not in dev.stdout + dev.stderr + held.stdout + held.stderr

    monkeypatch.setenv("SUBLEDGER_AGENT", "1")
    assert compare(whole, "dev").error_code == "E_APPROVAL_REQUIRED"
