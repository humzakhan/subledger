"""`model promote`, the one human step (SPEC-007 section 1.6, ADR-017), and the champion."""

import os
from collections.abc import Generator
from contextlib import contextmanager
from typing import TYPE_CHECKING, TextIO

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.scoring import tier
from subledger.scoring.console import Console, open_console
from subledger.scoring.evaluator import check_promotable_chain
from subledger.scoring.models import Champion, Report, ScoringFailure
from subledger.scoring.receipt import verify_receipt
from subledger.scoring.report import read_report, report_warnings
from subledger.storage.runs import RunStore

if TYPE_CHECKING:
    from subledger.storage.project import Project

__all__ = ["champion", "promote", "verified_champion"]


def _check_report(project: "Project", report: Report) -> None:
    """Raise the first of rows 2 to 4 of the precedence table that applies to a stored report."""
    if report.evidence != "real":
        raise SubledgerError(ErrorCode.E_GATE_EVIDENCE_NOT_REAL, "The report is smoke evidence.")
    if not report.gate.passed:
        raise SubledgerError(ErrorCode.E_GATE_FAILED, "The report failed the gate.")
    frozen = project.protected().holdout_state(report.task).frozen
    if frozen is None or report.lineage.task_spec_hash != frozen.spec_hash:
        raise SubledgerError(ErrorCode.E_GATE_FAILED, "report is stale")


def _check_chain(project: "Project", report: Report) -> None:
    """The checks of `eval run` again, and every upstream member is still the champion of its
    task (REQ-007-54). `E_VALIDATION` with a fixed message."""
    serving = report.gate_inputs.candidate
    for run in check_promotable_chain(project, report.task, report.run_id, serving):
        try:
            current, _ = verified_champion(project, run.task)
        except SubledgerError:
            current = None
        if current != run.run_id:
            raise SubledgerError(
                ErrorCode.E_VALIDATION, "An upstream model is not the champion of its task."
            )


def _refuse_agent(project: "Project") -> None:
    """An agent never promotes, with or without a terminal (REQ-007-39, REQ-007-44).

    The variable can only refuse. No environment value grants anything.
    """
    if "SUBLEDGER_AGENT" in os.environ or tier.is_agent_principal(
        tier.host_facts(), project.protected().agent_user()
    ):
        raise SubledgerError(ErrorCode.E_APPROVAL_REQUIRED, "An agent may not promote a model.")


@contextmanager
def _console(tty: TextIO | None) -> Generator[Console]:
    if tty is not None:
        yield Console(tty, tty)
        return
    with open_console() as console:
        yield console


def _summary(report: Report) -> str:
    primary = report.gate_inputs.primary
    metric = report.candidate.metrics[primary]
    coverage = report.candidate.automation.achieved_coverage
    return "\n".join(
        [
            f"Promote a model to champion of task {report.task}.",
            f"run: {report.run_id}",
            f"report: {report.report_id}",
            f"rung: {report.candidate.rung}",
            f"gate: PASSED on {report.evidence} evidence, tier {report.tier}",
            f"{primary}: {metric.value:.3f}",
            f"coverage: {coverage.value:.3f}",
            f"spec hash: {report.lineage.task_spec_hash}",
        ]
    )


def promote(project: "Project", task: str, run_id: str, *, tty: TextIO | None = None) -> Champion:
    """Promote a run after a person confirms on the controlling terminal.

    `ScoringFailure` with the first refusal that applies; nothing is inserted then. `tty` is a
    private test seam in place of the terminal; the CLI and API do not expose it.
    """
    run_dir = RunStore(project).get(run_id).run_dir
    report, digest = read_report(run_dir)
    if (report.task, report.run_id) != (task, run_id):
        missing = SubledgerError(ErrorCode.E_RUN_NOT_FOUND, "The task has no report for this run.")
        raise ScoringFailure([missing.to_item()])
    try:
        _check_report(project, report)
        _refuse_agent(project)
        verify_receipt(project, report, digest, run_dir)
        _check_chain(project, report)
        with _console(tty) as console:
            console.confirm(_summary(report), f"promote {run_id}")
        # Again, because the files may have changed while the person was reading.
        _check_report(project, report)
        verify_receipt(project, *read_report(run_dir), run_dir)
        _check_chain(project, report)
    except SubledgerError as error:
        raise ScoringFailure(
            [error.to_item()], run_id=run_id, warnings=report_warnings(report)
        ) from None
    record = project.protected().insert_champion_with_audit(
        task=task,
        run_id=run_id,
        report_id=report.report_id,
        spec_hash=report.lineage.task_spec_hash,
    )
    return Champion.model_validate(record.model_dump())


def champion(project: "Project", task: str) -> Champion:
    """Return the latest champion of a task, else `E_CHAMPION_NOT_FOUND` (`model.champion`)."""
    record = project.protected().champion(task)
    if record is None:
        raise SubledgerError(ErrorCode.E_CHAMPION_NOT_FOUND, "The task has no champion.")
    return Champion.model_validate(record.model_dump())


def verified_champion(project: "Project", task: str) -> tuple[str, str]:
    """Return the run id and serving rung of the champion after its receipt is verified.

    Every binding but the scorer hash is checked (REQ-007-45). `E_APPROVAL_REQUIRED` when the
    report or the artifact no longer matches what was promoted.
    """
    current = champion(project, task)
    run_dir = RunStore(project).get(current.run_id).run_dir
    report, digest = read_report(run_dir)
    if (report.task, report.run_id, report.report_id) != (task, current.run_id, current.report_id):
        raise SubledgerError(
            ErrorCode.E_APPROVAL_REQUIRED, "The report differs from the one that was promoted."
        )
    _check_report(project, report)
    verify_receipt(project, report, digest, run_dir, bind_scorer=False)
    return current.run_id, report.gate_inputs.candidate
