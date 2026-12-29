"""Operations on evaluations: `eval run`, `eval report` and `eval compare`.

The first two print by the stricter of the class the run stored and the class of its task.
"""

import os

from pydantic import BaseModel

from subledger.api.context import (
    bound_controls,
    load_task,
    open_project,
    redacted,
    require_normal_run,
    run_of_task,
)
from subledger.api.data import read_mapping
from subledger.api.models import EvalCompareRequest, EvalReportRequest, EvalRunRequest, ReportRef
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.operation import OpResult
from subledger.core.privacy import PrivacyClass, run_policy
from subledger.data.importer import SourceTable, read_caller_source, validate_rows
from subledger.jobs.models import JobState
from subledger.jobs.service import list_jobs, refresh
from subledger.scoring.compare import ReferenceAnswer, eval_compare
from subledger.scoring.evaluator import eval_run
from subledger.scoring.models import Report, ScoringFailure
from subledger.scoring.report import load_report
from subledger.shapes.enums import Shape
from subledger.storage.project import Project
from subledger.storage.runs import RunStore

__all__ = ["compare_eval", "read_eval", "run_eval"]


def _require_finished(project: Project, run_id: str) -> None:
    """`E_JOB_NOT_FINISHED` unless every job of the run succeeded (REQ-013-18).

    `dev_metrics.json` is written after the last job, so a run without it has a job still to come.
    """
    states = [refresh(project, job.job_id).state for job in list_jobs(project, run_id)]
    done = (RunStore(project).get(run_id).run_dir / "dev_metrics.json").is_file()
    if not done or any(state is not JobState.SUCCEEDED for state in states):
        message = "The training jobs of this run have not all succeeded."
        raise SubledgerError(ErrorCode.E_JOB_NOT_FINISHED, message)


def _reference(report: Report) -> ReportRef:
    return ReportRef(
        report_id=report.report_id,
        run_id=report.run_id,
        evidence=report.evidence,
        tier=report.tier,
        gate_passed=report.gate.passed,
        reason_codes=[reason.code for reason in report.gate.reasons],
        report_path=f"runs/{report.run_id}/report.json",
    )


def run_eval(request: EvalRunRequest) -> OpResult[BaseModel]:
    """`eval.run`: returns `Report`, or `ReportRef` for `local_only`."""
    project = open_project(request.project)
    spec = load_task(project, request.task)
    bound_controls(project, spec)
    record = run_of_task(project, spec.name, request.run)
    require_normal_run(record)
    _require_finished(project, request.run)
    privacy_class = run_policy(spec.privacy, record.config, record.run_dir).privacy_class
    private = privacy_class is PrivacyClass.LOCAL_ONLY
    try:
        result = eval_run(project, spec.name, request.run)
    except ScoringFailure as failure:
        if not private:
            raise
        data = failure.data
        raise ScoringFailure(
            failure.errors,
            _reference(data) if isinstance(data, Report) else None,
            failure.run_id,
            redacted(failure.warnings, privacy_class),
        ) from None
    data = result.data
    return OpResult[BaseModel](
        data=_reference(data) if private and data is not None else data,
        warnings=redacted(result.warnings, privacy_class),
        run_id=request.run,
    )


def read_eval(request: EvalReportRequest) -> OpResult[BaseModel]:
    """`eval.report`: the stored report of a run, as `eval run` would return it."""
    project = open_project(request.project)
    record = RunStore(project).get(request.run)
    spec = load_task(project, record.task)
    bound_controls(project, spec)
    require_normal_run(record)
    report = load_report(project, request.run)
    policy = run_policy(spec.privacy, record.config, record.run_dir)
    private = policy.privacy_class is PrivacyClass.LOCAL_ONLY
    data = _reference(report) if private else report
    return OpResult(data=data, run_id=request.run)


def _accepted(value: object) -> bool:
    if isinstance(value, bool):
        return value
    text = value.lower() if isinstance(value, str) else None
    if text in ("true", "false"):
        return text == "true"
    message = "The accepted column must hold true or false on every row."
    raise SubledgerError(ErrorCode.E_VALIDATION, message)


def _answer(row: dict[str, object], request: EvalCompareRequest) -> ReferenceAnswer:
    label = row[request.label_column]
    accepted = _accepted(row[request.accepted_column])
    return ReferenceAnswer(None if label in (None, "") else str(label), accepted)


def _require_columns(table: SourceTable, request: EvalCompareRequest) -> None:
    if not {request.label_column, request.accepted_column} <= set(table.columns):
        message = "The file has no --label-column or no --accepted-column of that name."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)


def compare_eval(request: EvalCompareRequest) -> OpResult[BaseModel]:
    """`eval.compare`: returns `Comparison`, totals only, also for `local_only`.

    A person runs it: the file holds the right label of rows that no agent may see.
    """
    if "SUBLEDGER_AGENT" in os.environ:
        message = "A comparison with another model is a step for a person."
        raise SubledgerError(ErrorCode.E_APPROVAL_REQUIRED, message)
    project = open_project(request.project)
    spec = load_task(project, request.task)
    if spec.shape is Shape.MATCH:  # before the file: a Match run has no label to compare
        message = "`eval compare` works for a Classify task only."
        hint = "Read the report of `eval run` for a Match run."
        raise SubledgerError(ErrorCode.E_SHAPE_NOT_IMPLEMENTED, message, hint)
    bound_controls(project, spec)
    require_normal_run(run_of_task(project, spec.name, request.run))
    _require_finished(project, request.run)
    mapping = read_mapping(request.mapping_file, project)
    _, table = read_caller_source(request.file, project)
    _require_columns(table, request)
    # The import pipeline gives each row the id it got in the carve.
    answers = {
        record.row_id: _answer(table.rows[record.source_row - 1], request)
        for record in validate_rows(spec, table, mapping).records
    }
    result = eval_compare(project, spec.name, request.run, request.split, answers)
    return OpResult(data=result, run_id=request.run)
