"""Operations about Subledger itself."""

import importlib
import importlib.util
import os
import stat
import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from subledger.api.catalog import COMMANDS
from subledger.api.context import project_start
from subledger.api.models import (
    CommandCatalog,
    CommandsRequest,
    DoctorCheck,
    DoctorReport,
    DoctorRequest,
    JsonSchemaDocument,
    PredictResult,
    PredictSummary,
    ProjectInfo,
    ReportRef,
    RunStartResult,
    SchemaRequest,
)
from subledger.backends.base import ArtifactManifest, Capabilities, JobSpec
from subledger.core.envelope import Envelope
from subledger.core.errors import (
    DEFAULT_HINTS,
    ErrorCode,
    ErrorItem,
    OpFailure,
    SubledgerError,
)
from subledger.core.operation import OpResult
from subledger.data.models import ImportResult
from subledger.scoring.models import Report
from subledger.storage.project import Project, ProjectConfig
from subledger.taskspec.models import TaskSpec
from subledger.taskspec.schemas import money_schema

__all__ = ["list_commands", "run_doctor", "show_schema"]

_SCHEMAS: dict[str, type[BaseModel]] = {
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
    "project-info": ProjectInfo,
    "predict-summary": PredictSummary,
    "report-ref": ReportRef,
}

_TIERS = {
    "T0": "T0 convention: nothing stops a process from reading the source or the holdout",
    "pending": "pending: the carve is unfinished, so run it again with --resume",
    "T1": "T1 sealed: stops reading the source or holdout from the project directory, "
    "not a process that runs as the same OS user",
}


def list_commands(request: CommandsRequest) -> OpResult[BaseModel]:
    """`meta.commands`: returns `CommandCatalog`."""
    return OpResult[BaseModel](data=CommandCatalog(catalog_version=1, commands=list(COMMANDS)))


def show_schema(request: SchemaRequest) -> OpResult[BaseModel]:
    """`meta.schema`: returns a JSON Schema object."""
    if request.type == "money":  # `$defs/money`, a definition with no model (REQ-013-39)
        return OpResult[BaseModel](data=JsonSchemaDocument(money_schema()))
    model = _SCHEMAS.get(request.type)
    if model is None:
        raise SubledgerError(ErrorCode.E_SCHEMA_UNKNOWN, "There is no schema type with that name.")
    return OpResult[BaseModel](data=JsonSchemaDocument(model.model_json_schema()))


def _check(
    check_id: str, status: Literal["ok", "warn", "fail"], message: str, hint: str | None = None
) -> DoctorCheck:
    return DoctorCheck(id=check_id, status=status, message=message, hint=hint)


def _installed(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def _find_root(flag: Path | None) -> Path | None:
    start = (project_start(flag) or Path.cwd()).resolve()
    return next((p for p in (start, *start.parents) if (p / "project.toml").is_file()), None)


def _store_problem(project: Project) -> str | None:
    root = project.protected().root.resolve()
    inside = project.root.resolve()
    if root.is_relative_to(inside) or inside.is_relative_to(root):
        return "The protected store and the project directory overlap."
    if os.name != "nt":  # Windows has no POSIX mode bits
        for path in (root, *root.rglob("*")):
            expected = 0o700 if path.is_dir() else 0o600
            if stat.S_IMODE(path.stat().st_mode) != expected:
                return "A file or directory of the protected store has a wrong mode."
    return None


def _tier(project: Project, task: str) -> str:
    store = project.protected()
    state = store.holdout_state(task).carve_state
    if state == "pending":
        return "pending"
    record = store.carve_record(task)
    return (
        "T1" if state == "complete" and record is not None and store.sealed_matches(task) else "T0"
    )


def _project_checks(flag: Path | None) -> list[DoctorCheck]:
    """`project_found`, `protected_store` and `tier`."""
    root = _find_root(flag)
    if root is None:
        hint = "Run project init, or pass --project."
        return [
            _check("project_found", "warn", "No project was found.", hint),
            _check("protected_store", "warn", "Not checked without a project."),
            _check("tier", "warn", "No task to report without a project."),
        ]
    found = _check("project_found", "ok", "A project was found.")
    try:
        project = Project.open(root)
        problem = _store_problem(project)
    except SubledgerError as err:
        return [
            found,
            _check("protected_store", "fail", err.message, err.hint),
            _check("tier", "warn", "Not checked without the protected store."),
        ]
    store = (
        _check("protected_store", "ok", "The protected store matches this project.")
        if problem is None
        else _check("protected_store", "fail", problem, "Restore the modes set by project init.")
    )
    tasks = sorted(path.parent.name for path in project.root.glob("tasks/*/task.yaml"))
    lines = [f"{task}: {_TIERS[_tier(project, task)]}" for task in tasks]
    return [found, store, _check("tier", "ok", "; ".join(lines) or "No task yet.")]


def run_doctor(request: DoctorRequest) -> OpResult[BaseModel]:
    """`meta.doctor`: returns `DoctorReport` (SPEC-013 section 1.8)."""
    python_ok = sys.version_info[:2] == (3, 12)
    try:
        importlib.import_module("subledger")
        imports_ok = True
    except ImportError:
        imports_ok = False
    train = _installed("sklearn")
    banned = [name for name in ("fitz", "pymupdf") if _installed(name)]
    checks = [
        _check("python_version", "ok" if python_ok else "fail", "Python 3.12 is required."),
        _check("core_imports", "ok" if imports_ok else "fail", "import subledger"),
        _check(
            "extra_train",
            "ok" if train else "warn",
            "The train extra is installed." if train else "scikit-learn is not installed.",
            None if train else 'pip install "subledger[train]"',
        ),
        *_project_checks(request.project),
        _check(
            "banned_packages",
            "fail" if banned else "ok",
            f"Banned packages: {', '.join(banned)}." if banned else "No banned package.",
        ),
    ]
    ok = all(check.status != "fail" for check in checks)
    report = DoctorReport(ok=ok, checks=checks)
    if not ok:
        error = ErrorItem(
            code=ErrorCode.E_CHECK_FAILED,
            message="At least one doctor check failed.",
            hint=DEFAULT_HINTS[ErrorCode.E_CHECK_FAILED],
        )
        raise OpFailure([error], report)
    return OpResult[BaseModel](data=report)
