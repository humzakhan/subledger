"""`schema` and `doctor`."""

from pathlib import Path

import pytest

from subledger.api.models import CommandCatalog, DoctorReport, PredictResult, RunStartResult
from subledger.backends.base import ArtifactManifest, Capabilities, JobSpec
from subledger.core.envelope import Envelope
from subledger.core.errors import ErrorItem
from subledger.data.models import ImportResult
from subledger.hardware.profile import HardwareProfile
from subledger.scoring.models import Champion, Report
from subledger.storage.project import ProjectConfig
from subledger.taskspec.models import TaskSpec
from subledger.taskspec.schemas import money_schema
from subledger.testing.project import make_project
from tests.cli.conftest import TASK, write_csv, write_task

# The names of SPEC-013 section 1.4.
_SCHEMAS = {
    "envelope": Envelope,
    "error-item": ErrorItem,
    "task-spec": TaskSpec,
    "job-spec": JobSpec,
    "report": Report,
    "import-result": ImportResult,
    "capabilities": Capabilities,
    "artifact-manifest": ArtifactManifest,
    "project-config": ProjectConfig,
    "predict-result": PredictResult,
    "command-catalog": CommandCatalog,
    "run-start-result": RunStartResult,
    "doctor-report": DoctorReport,
    "champion": Champion,
}
_CHECKS = [
    "python_version",
    "core_imports",
    "extra_train",
    "project_found",
    "protected_store",
    "tier",
    "banned_packages",
]


def test_req_013_10_schema_command(cli) -> None:
    """REQ-013-10: `subledger schema TYPE` MUST return `model_json_schema()` of the named type for
    every name in section 1.4 and `E_SCHEMA_UNKNOWN` for any other name."""
    for name, model in _SCHEMAS.items():
        result = cli("schema", name, "--json")
        assert result.code == 0, name
        assert result.envelope["data"] == model.model_json_schema(), name
    assert cli("schema", "no-such-type", "--json").error_code == "E_SCHEMA_UNKNOWN"


def test_req_013_11_doctor_checks_and_exit(
    cli,
    locked,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-013-11: `doctor` MUST return the check ids in section 1.8, MUST return `E_CHECK_FAILED`
    when any check has status `fail`, and its `tier` check MUST name `T0` for a task with no carve
    and `T1` for a carved task."""

    def checks(result) -> dict:
        return {c["id"]: c for c in result.envelope["data"]["checks"]}

    monkeypatch.chdir(tmp_path)
    outside = cli("doctor", "--json")
    assert list(checks(outside)) == _CHECKS
    assert outside.code == 0
    assert checks(outside)["project_found"]["status"] == "warn"

    bare = make_project(tmp_path, name="bare").root
    write_task(bare, ("alpha", "bravo"), "local_only")
    uncarved = cli("doctor", "--project", str(bare), "--json")
    assert f"{TASK}: T0" in checks(uncarved)["tier"]["message"]

    project = locked()
    carved = project.run("doctor")
    assert carved.code == 0, carved.stdout
    assert f"{TASK}: T1" in checks(carved)["tier"]["message"]

    (tmp_path / "shadow").mkdir()
    (tmp_path / "shadow" / "fitz.py").write_text("", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path / "shadow"))
    failed = cli("doctor", "--json")
    assert checks(failed)["banned_packages"]["status"] == "fail"
    assert failed.error_code == "E_CHECK_FAILED"
    assert failed.code == 3


def test_req_013_39_money_schema_and_hint(cli, tmp_path: Path) -> None:
    """REQ-013-39: `subledger schema money` MUST return `taskspec.schemas.money_schema()`, and the
    hint of an `E_VALIDATION` error whose pointer names a field declared as
    `$ref: "#/$defs/money"` MUST name `subledger schema money`, and so MUST the help of the
    `--input` argument of `predict run` in the `commands` table."""
    listed = cli("commands", "--json").envelope["data"]["commands"]
    predict = next(command for command in listed if command["path"] == ["predict", "run"])
    help_ = next(arg["help"] for arg in predict["args"] if arg["name"] == "--input")
    for name in ("amount_minor", "currency", "`subledger schema money`"):
        assert name in help_
    served = cli("schema", "money", "--json")
    assert served.code == 0, served.stdout
    assert served.envelope["data"] == money_schema()

    labels = ("alpha", "bravo")
    root = make_project(tmp_path, name="money").root
    write_task(root, labels, "local_only")
    task_file = root / "tasks" / TASK / "task.yaml"
    before = "    description: {type: string, minLength: 1}\n"
    text = task_file.read_text(encoding="utf-8")
    assert before in text
    money = '    amount: {$ref: "#/$defs/money"}\n'
    task_file.write_text(text.replace(before, before + money), encoding="utf-8", newline="\n")
    source = tmp_path / "rows.csv"
    write_csv(source, labels)
    header, *rows = source.read_text(encoding="utf-8").splitlines()
    lines = [f"{header},amount,currency", *(f"{row},1.00,USD" for row in rows)]
    source.write_text("".join(f"{line}\n" for line in lines), encoding="utf-8", newline="\n")
    at_project = ("--task", TASK, "--project", str(root), "--json")
    carve = cli("data", "carve", str(source), "--provenance", "synthetic", *at_project)
    assert carve.code == 0, carve.stdout
    started = cli("run", "start", "--dataset", carve.envelope["data"]["ds_id"], *at_project)
    assert started.code == 0, started.stdout

    item = '{"date": "2025-01-01", "description": "alpha ash memo", "amount": "42.50"}'
    run_id = started.envelope["data"]["run_id"]
    refused = cli("predict", "run", "--run", run_id, "--input", item, *at_project)
    assert refused.error_code == "E_VALIDATION"
    assert "`subledger schema money`" in refused.envelope["errors"][0]["hint"]
    assert "42.50" not in refused.stdout + refused.stderr


def test_req_013_24_model_hardware_backend_outputs(cli) -> None:
    """REQ-013-24: `model list` MUST return verified entries by default and all entries with
    `--all`, and `hardware show` and `backend capabilities` MUST return the types in the table."""
    verified = cli("model", "list", "--json").envelope["data"]["models"]
    every = cli("model", "list", "--all", "--json").envelope["data"]["models"]
    assert all(entry["verified"] for entry in verified)
    assert {e["id"] for e in verified} < {e["id"] for e in every}
    assert any(not entry["verified"] for entry in every)
    shown = cli("hardware", "show", "--json").envelope["data"]
    assert HardwareProfile.model_validate(shown).cpu_cores >= 1
    # No `backend capabilities` command is in the tables of sections 1.3 and 1.11; its type is.
    data = cli("schema", "capabilities", "--json").envelope["data"]
    assert data == Capabilities.model_json_schema()
