"""`schema` and `doctor`."""

from pathlib import Path

import pytest

from subledger.api.models import CommandCatalog, DoctorReport, PredictResult, RunStartResult
from subledger.backends.base import ArtifactManifest, Capabilities, JobSpec
from subledger.core.envelope import Envelope
from subledger.core.errors import ErrorItem
from subledger.data.models import ImportResult
from subledger.scoring.models import Report
from subledger.storage.project import ProjectConfig
from subledger.taskspec.models import TaskSpec
from subledger.testing.project import make_project
from tests.cli.conftest import TASK, write_task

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
    assert cli("schema", "champion", "--json").error_code == "E_SCHEMA_UNKNOWN"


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
