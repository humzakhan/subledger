"""The protected receipt that ties a report to what was scored (REQ-007-39).

A fresh `eval run` score writes it, keyed by `(report_id, run_id)` because identical runs share a
report id. Promotion and champion predictions compare it with the files as they are now, so an
edited report or a swapped artifact is refused.
"""

import re
from pathlib import Path
from typing import TYPE_CHECKING, Final

from subledger.backends.base import MANIFEST_FILE, verify_manifest
from subledger.backends.threshold import load_decision
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import canonical_json, sha256_file
from subledger.scoring.models import Report
from subledger.scoring.report import scorer_hash
from subledger.storage.records import Receipt

if TYPE_CHECKING:
    from subledger.storage.project import Project

__all__ = ["artifact_dir", "record_receipt", "verify_receipt"]

_RUNG: Final = re.compile(r"[a-z][a-z0-9_]*")


def _mismatch(message: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_APPROVAL_REQUIRED, message)


def artifact_dir(run_dir: Path, rung: str) -> Path:
    """Return the artifact directory of a rung. `E_VALIDATION` for a name that is not a rung's."""
    if _RUNG.fullmatch(rung) is None:
        raise SubledgerError(ErrorCode.E_VALIDATION, "The serving rung name is not valid.")
    return run_dir / "artifacts" / rung


def _threshold(value: float | None) -> str | None:
    return None if value is None else canonical_json(value).decode("utf-8")


def record_receipt(project: "Project", report: Report, report_sha256: str) -> None:
    """Keep the receipt of a freshly written `report.json`, whose bytes hash to `report_sha256`.

    It replaces the receipt of an earlier score of the same run.
    """
    project.protected().write_receipt(
        Receipt(
            report_id=report.report_id,
            task=report.task,
            run_id=report.run_id,
            project_id=project.config.project_id,
            holdout_hash=report.holdout_hash,
            scorer_hash=report.scorer_hash,
            report_sha256=report_sha256,
            artifact_sha256=report.lineage.artifact_manifest_sha256,
            threshold=_threshold(report.candidate.automation.threshold),
        )
    )


def verify_receipt(
    project: "Project",
    report: Report,
    report_sha256: str,
    run_dir: Path,
    *,
    bind_scorer: bool = True,
) -> None:
    """Compare the receipt with the report file, the serving artifact, the holdout and the scorer.

    `report` and `report_sha256` come from one read of `report.json`. `bind_scorer` is False only
    to serve the champion, which a scorer upgrade must not stop. `E_APPROVAL_REQUIRED` when there
    is no receipt or any bound value differs. An artifact whose files do not match its own
    manifest raises `E_VALIDATION`.
    """
    store = project.protected()
    receipt = store.get_receipt(report_id=report.report_id, run_id=report.run_id)
    if receipt is None:
        raise _mismatch("No evaluation receipt matches this report.")
    directory = artifact_dir(run_dir, report.gate_inputs.candidate)
    verify_manifest(directory)
    current = Receipt(
        report_id=report.report_id,
        task=report.task,
        run_id=report.run_id,
        project_id=project.config.project_id,
        holdout_hash=store.holdout_state(report.task).holdout_hash or "",
        scorer_hash=scorer_hash() if bind_scorer else receipt.scorer_hash,
        report_sha256=report_sha256,
        artifact_sha256=sha256_file(directory / MANIFEST_FILE),
        threshold=_threshold(load_decision(directory).threshold),
    )
    if current != receipt:
        raise _mismatch("The report or the artifact differs from the evaluation receipt.")
