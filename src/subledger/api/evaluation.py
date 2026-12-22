"""Operations on evaluations."""

from pydantic import BaseModel

from subledger.api.context import bound_controls, load_task, open_project, redacted, run_of_task
from subledger.api.models import EvalRunRequest, ReportRef
from subledger.core.operation import OpResult
from subledger.scoring.evaluator import eval_run
from subledger.scoring.models import Report, ScoringFailure

__all__ = ["run_eval"]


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
    frozen = bound_controls(project, spec)
    run_of_task(project, spec.name, request.run)
    private = frozen.privacy_class == "local_only"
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
            redacted(failure.warnings, frozen.privacy_class),
        ) from None
    data = result.data
    return OpResult[BaseModel](
        data=_reference(data) if private and data is not None else data,
        warnings=redacted(result.warnings, frozen.privacy_class),
        run_id=request.run,
    )
