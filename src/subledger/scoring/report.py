"""The report files, the report id and the scorer code hash (SPEC-007 section 1.3)."""

from typing import TYPE_CHECKING

from subledger.scoring.models import Report

if TYPE_CHECKING:
    from subledger.storage.project import Project

__all__ = ["load_report", "render_markdown", "scorer_hash"]


def scorer_hash() -> str:
    """Return the SHA-256 over the bytes of the scoring `*.py` files in name order."""
    raise NotImplementedError


def render_markdown(report: Report) -> str:
    """Return `report.md` for a report."""
    raise NotImplementedError


def load_report(project: "Project", run_id: str) -> Report:
    """Return the stored `report.json` of a run (`eval.report`); `E_RUN_NOT_FOUND` if none."""
    raise NotImplementedError
