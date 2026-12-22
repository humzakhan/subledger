"""`model promote` in M0: the precedence table of SPEC-007 section 1.6, which always refuses."""

from typing import TYPE_CHECKING, TextIO

from subledger.core.errors import DEFAULT_HINTS, ErrorCode, ErrorItem, WarningItem
from subledger.scoring.models import Champion, Report, ScoringFailure
from subledger.scoring.report import load_report, report_warnings

if TYPE_CHECKING:
    from subledger.storage.project import Project

__all__ = ["promote"]


def _refusal(project: "Project", report: Report) -> tuple[ErrorCode, str]:
    """Return the first row of the precedence table that applies to a stored report."""
    if report.evidence != "real":
        return ErrorCode.E_GATE_EVIDENCE_NOT_REAL, "The report is smoke evidence."
    if not report.gate.passed:
        return ErrorCode.E_GATE_FAILED, "The report failed the gate."
    frozen = project.protected().holdout_state(report.task).frozen
    if frozen is None or report.lineage.task_spec_hash != frozen.spec_hash:
        return ErrorCode.E_GATE_FAILED, "report is stale"
    return ErrorCode.E_APPROVAL_REQUIRED, "Promotion needs a human step that M0 does not build."


def promote(project: "Project", task: str, run_id: str, *, tty: TextIO | None = None) -> Champion:
    """Raise the first refusal that applies. M0 never writes a champion or reads a terminal.

    `tty` is a private test seam for M1; the CLI and API do not expose it.
    """
    report = load_report(project, run_id)
    if report.task != task:
        raise ScoringFailure(
            [_item(ErrorCode.E_RUN_NOT_FOUND, "The task has no report for this run.")]
        )
    code, message = _refusal(project, report)
    warnings: list[WarningItem] = report_warnings(report)
    raise ScoringFailure([_item(code, message)], run_id=run_id, warnings=warnings)


def _item(code: ErrorCode, message: str) -> ErrorItem:
    return ErrorItem(code=code, message=message, hint=DEFAULT_HINTS[code])
