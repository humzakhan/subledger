"""The synthetic flow of the M0 gate (SPEC-004 section 1.6). Synthetic data: a smoke test."""

import importlib.util
import json
import re
import sqlite3
from collections.abc import Callable
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, override

import pytest

from subledger.backends import Capabilities, register_backend, registry
from subledger.backends.local_cpu import BACKEND_NAME, LocalCpuBackend
from subledger.cli.main import main
from subledger.core.envelope import Envelope
from subledger.scoring.gate import replay_gate
from subledger.scoring.models import Report
from subledger.taskspec.loader import load_task_file
from subledger.testing.leakscan import scan

if TYPE_CHECKING:
    from tests.e2e.conftest import FlowResult, Workspace

pytestmark = pytest.mark.e2e

_needs_sklearn = pytest.mark.skipif(
    importlib.util.find_spec("sklearn") is None,
    reason="run start trains tfidf_logreg: install subledger[train]",
)

_TASK = "classify-expense"
_LABELS = frozenset(
    {
        "meals",
        "office_supplies",
        "software",
        "travel",
        "utilities",
        "rent",
        "payroll",
        "bank_fees",
    }
)
_COMPARATORS = {"majority", "keyword_rules", "payee_lookup"}


def _report(workspace: "Workspace", flow: "FlowResult") -> tuple[Report, Path]:
    """The full report of the run. A `local_only` `eval run` prints only its reference."""
    path = workspace.project / str(flow.evaluation.data["report_path"])
    return Report.model_validate_json(path.read_bytes()), path


def _protected_dir(workspace: "Workspace", flow: "FlowResult") -> Path:
    return workspace.protected / str(flow.init.data["project_id"])


@_needs_sklearn
def test_req_004_14_full_flow_via_cli_subprocess(workspace: "Workspace") -> None:
    """REQ-004-14: Starting from an empty directory, the flow in section 1.6 MUST run through the
    real CLI as a subprocess and MUST end with a smoke report; `predict run` prints no label and
    `model promote` MUST exit 4 with `E_GATE_EVIDENCE_NOT_REAL` and write no champion.
    """
    assert list(workspace.root.iterdir()) == []
    flow = workspace.run_flow()
    assert flow.carve.data["tier"] == "T1"

    report, report_path = _report(workspace, flow)
    assert report_path.with_name("report.md").is_file()
    # A failed gate is a valid smoke outcome: the verdict is not pinned.
    assert flow.evaluation.exit_code == (0 if report.gate.passed else 4)
    assert flow.evaluation.error_codes == ([] if report.gate.passed else ["E_GATE_FAILED"])
    assert "smoke_evidence" in flow.evaluation.warning_codes
    assert (report.evidence, report.promotable, report.tier) == ("smoke", False, "T1")
    assert report.scorer_hash
    assert report.candidate.rung == "tfidf_logreg"
    assert "accuracy_at_coverage" in report.candidate.metrics
    assert sorted(row.rung for row in report.baselines) == sorted(_COMPARATORS)
    assert report.increment.versus == "payee_lookup"
    assert report.gate == replay_gate(
        report.gate_inputs, report.candidate, report.baselines, report.n_holdout, report.n_units
    )

    predict = flow.predict.expect(0, 6)
    assert predict.error_codes == ([] if predict.exit_code == 0 else ["E_NEEDS_REVIEW"])
    assert predict.data["n_items"] == 3
    printed = predict.stdout + predict.stderr
    assert not [label for label in sorted(_LABELS) if re.search(rf"\b{label}\b", printed)]
    outputs = _protected_dir(workspace, flow) / "outputs" / _TASK
    raw = (outputs / f"{predict.data['result_ref']}.jsonl").read_text(encoding="utf-8")
    items = [json.loads(line) for line in raw.splitlines()]
    assert len(items) == len(flow.predict_inputs)
    for item in items:
        assert item["label"] in _LABELS
        assert 0.0 <= item["confidence"] <= 1.0

    flow.promote.expect(4)
    assert flow.promote.error_codes == ["E_GATE_EVIDENCE_NOT_REAL"]
    database = _protected_dir(workspace, flow) / "protected.sqlite"
    with closing(sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM champions").fetchone() == (0,)


class _FlaggedBackend(LocalCpuBackend):
    """`local-cpu` that declares another data route. It must be refused before it trains."""

    def __init__(self, project_root: Path, **flags: bool) -> None:
        super().__init__(project_root)
        self._flags = flags

    @override
    def capabilities(self) -> Capabilities:
        return super().capabilities().model_copy(update=self._flags)


@pytest.fixture
def restored_registry(monkeypatch: pytest.MonkeyPatch) -> None:
    """Give the test its own backend registry. pytest puts the real one back afterwards."""
    monkeypatch.setattr(registry, "_BACKENDS", {BACKEND_NAME: LocalCpuBackend})


@pytest.mark.usefixtures("restored_registry")
def test_req_004_16_privacy_refusal_exit_8_and_no_side_effects(
    workspace: "Workspace",
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """REQ-004-16: `run start` for the `local_only` example task with a test backend whose
    `data_leaves_machine` is true, and again with one whose `requires_network` is true, MUST exit
    8, and no file under `runs/` MUST exist afterwards.
    """
    register_backend(
        "test-leaves-machine", lambda root: _FlaggedBackend(root, data_leaves_machine=True)
    )
    register_backend(
        "test-needs-network", lambda root: _FlaggedBackend(root, requires_network=True)
    )
    workspace.generate()
    workspace.init_project()
    dataset_id = str(workspace.carve().data["ds_id"])
    # The registry lives in this process, so the CLI runs here, in the workspace's environment.
    for name, value in workspace.environment().items():
        monkeypatch.setenv(name, value)

    for backend in ("test-leaves-machine", "test-needs-network"):
        capsys.readouterr()
        exit_code = main(
            [
                *("run", "start", "--task", _TASK, "--dataset", dataset_id, "--backend", backend),
                *("--project", str(workspace.project), "--json"),
            ]
        )
        envelope = Envelope.model_validate_json(capsys.readouterr().out)
        assert exit_code == 8
        assert [str(error.code) for error in envelope.errors] == ["E_PRIVACY_REFUSED"]
        assert not [path for path in (workspace.project / "runs").rglob("*") if path.is_file()]


def _only_in_class_list(path: Path, sentinel: str, jobs: Path, labels: object) -> bool:
    """True for `<jobs>/<job_id>/jobspec.json` whose `params.labels_json` is exactly the task's
    declared `labels` and which holds `sentinel` nowhere else.
    """
    if path.name != "jobspec.json" or path.parent.parent != jobs:
        return False
    spec = json.loads(path.read_text(encoding="utf-8"))
    class_list = spec["params"].pop("labels_json", None)
    return (
        class_list is not None
        and json.loads(class_list) == labels
        and sentinel not in json.dumps(spec)
    )


def _plant_sentinels(workspace: "Workspace") -> int:
    """Mark the rows of the last month (all in the holdout of a 70/15/15 time split) with a text
    and a label sentinel, and the rows of the first month (train) with another text sentinel.
    Return the number of rows marked for the holdout.
    """
    source = workspace.generate()
    header, *lines = source.read_text(encoding="utf-8").splitlines()
    planted = [header]
    n_holdout_marked = 0
    for line in lines:
        day, description, amount, currency, label = line.split(",")
        if day >= "2025-12-01":
            description, label = f"{description} zzholdouttext", "zzholdoutlabel"
            n_holdout_marked += 1
        elif day < "2025-02-01":
            description = f"{description} zztraintext"
        planted.append(",".join((day, description, amount, currency, label)))
    source.write_text("".join(f"{line}\n" for line in planted), encoding="utf-8")
    return n_holdout_marked


@_needs_sklearn
def test_req_004_17_holdout_rows_absent_from_project_dir(
    workspace: "Workspace", example_task_path: Path
) -> None:
    """REQ-004-17: After the flow with sentinel strings planted in the holdout rows' text and
    labels, `leakscan.scan` over the project directory, the captured stdout and stderr of every
    command, and `report.json` and `report.md` MUST find no sentinel.
    """
    # A holdout label must be a declared label, or its row is quarantined instead of held out.
    text = example_task_path.read_text(encoding="utf-8")
    assert text.count("bank_fees]") == 2
    task_with_sentinel = workspace.root / "task.yaml"
    task_with_sentinel.write_text(
        text.replace("bank_fees]", "bank_fees, zzholdoutlabel]"), encoding="utf-8"
    )
    workspace = replace(workspace, task_file=task_with_sentinel)
    n_marked = _plant_sentinels(workspace)
    flow = workspace.run_flow()
    # Every row was accepted, and the time split holds out the latest rows, so a holdout at least
    # as large as the marked month holds all of it. Counts only.
    assert flow.carve.data["n_quarantined"] == 0
    assert flow.carve.data["n_accepted"] == flow.carve.data["n_source_rows"]
    n_holdout = flow.carve.data["n_holdout"]
    assert isinstance(n_holdout, int)
    assert n_holdout >= n_marked > 0
    # A command that crashed prints no row, so check that each one ran before the scan.
    flow.evaluation.expect(0, 4)
    flow.predict.expect(0, 6)
    flow.promote.expect(4)
    doctor = workspace.cli("doctor").expect(0)
    _, report_path = _report(workspace, flow)
    assert report_path.with_name("report.md").is_file()
    commands = [*flow.commands, doctor]

    hits = scan(
        workspace.project,  # holds report.json and report.md
        ["zzholdouttext", "zzholdoutlabel", "zztraintext"],
        stdout="".join(command.stdout for command in commands),
        stderr="".join(command.stderr for command in commands),
    )
    assert not [hit for hit in hits if hit.sentinel == "zzholdouttext"]
    jobs = workspace.project / ".subledger" / "jobs"
    declared = load_task_file(workspace.project / "tasks" / _TASK / "task.yaml")
    labels = declared.shape_config["labels"]
    # The label sentinel is a declared class name, so the task file, the models' class lists and
    # the class list a job spec passes to its training worker may hold it. Nothing else may.
    assert not [
        hit
        for hit in hits
        if hit.sentinel == "zzholdoutlabel"
        and not (hit.where.endswith(".yaml") or "artifacts" in Path(hit.where).parts)
        and not _only_in_class_list(Path(hit.where), hit.sentinel, jobs, labels)
    ]
    # Train rows do belong in the dataset, which shows the scan sees it, but never in output.
    train_hits = [hit for hit in hits if hit.sentinel == "zztraintext"]
    assert any(hit.where.endswith("rows.parquet") for hit in train_hits)
    assert not [
        hit
        for hit in train_hits
        if hit.where in {"stdout", "stderr"} or Path(hit.where).name.startswith("report.")
    ]


@_needs_sklearn
def test_req_004_19_two_runs_same_numbers(make_workspace: "Callable[[str], Workspace]") -> None:
    """REQ-004-19: Running the flow twice in two empty directories MUST give the same
    `dataset_hash`, the same metric counts, the same `holdout_hash`, the same artifact manifest
    hash and the same `report_id`. The test passes no idempotency key.
    """
    outcomes: list[dict[str, object]] = []
    for name in ("first", "second"):
        workspace = make_workspace(name)
        flow = workspace.run_flow()
        report, _ = _report(workspace, flow)
        rows = [report.candidate, *report.baselines]
        outcomes.append(
            {
                "dataset_hash": flow.run.data["dataset_hash"],
                "metric_counts": {
                    (row.rung, key): (metric.num, metric.den)
                    for row in rows
                    for key, metric in row.metrics.items()
                },
                "automation_counts": {
                    row.rung: (
                        row.automation.n,
                        row.automation.n_accepted,
                        row.automation.accepted_errors,
                    )
                    for row in rows
                },
                "holdout_hash": report.holdout_hash,
                "manifest_hash": report.lineage.artifact_manifest_sha256,
                "report_id": report.report_id,
            }
        )
    assert outcomes[0] == outcomes[1]


@_needs_sklearn
def test_req_004_20_doctor_ok_and_tier_t1(workspace: "Workspace") -> None:
    """REQ-004-20: After the flow, `subledger doctor --json` MUST return `ok`, and the message of
    its check with id `tier` (SPEC-013 section 1.8) MUST name `T1`.
    """
    workspace.run_flow()
    doctor = workspace.cli("doctor").expect(0)
    assert doctor.envelope.ok
    assert doctor.data["ok"] is True
    checks = doctor.data["checks"]
    assert isinstance(checks, list)
    by_id = {check["id"]: check for check in checks if isinstance(check, dict)}
    assert "T1" in str(by_id["tier"]["message"])
