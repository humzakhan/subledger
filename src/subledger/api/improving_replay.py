"""Read the stored report of a replay for `improve diagnose` (SPEC-018 section 1.6).

It reads `replay/report.json` of the run and nothing else of it: no prediction file and no row.
"""

from fractions import Fraction
from typing import Literal

from pydantic import BaseModel, ValidationError

from subledger.api.context import isolation_tier
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.improve.models import Improve
from subledger.improve.replay import ReplayFacts, advise, check_counts
from subledger.replay.report import WindowCounts, pooled_counts
from subledger.scoring.report import scorer_hash
from subledger.storage.project import Project
from subledger.storage.runs import RunRecord
from subledger.taskspec.loader import spec_hash
from subledger.taskspec.models import TaskSpec

__all__ = ["replay_advice"]


class _Entry(BaseModel):
    """The fields of a report entry that the advice reads."""

    name: str
    state: Literal["succeeded", "failed"]
    windows: list[WindowCounts]


class _Report(BaseModel):
    run_id: str
    task: str
    dataset_hash: str
    file_sha256: str
    reference: str
    months: list[str]
    entries: list[_Entry]
    n_settings_tried: int


def _invalid(message: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, message)


def _read(record: RunRecord) -> _Report:
    """The report of this run. A report of another run or of other data is refused."""
    path = record.run_dir / "replay" / "report.json"
    if not path.is_file():
        message = "This replay has no report yet. Finish it with replay run --resume."
        raise SubledgerError(ErrorCode.E_JOB_NOT_FINISHED, message)
    try:
        report = _Report.model_validate_json(path.read_bytes())
    except ValidationError:
        raise _invalid("The replay report cannot be read.") from None
    config = record.config
    configured = config.get("entries")
    same = (
        report.run_id == record.run_id
        and report.task == record.task
        and report.dataset_hash == config.get("dataset_hash")
        and report.file_sha256 == config.get("file_sha256")
        and isinstance(configured, list)
        and len(report.entries) == len(configured)
    )
    if not same:
        raise _invalid("The replay report does not match its run.")
    return report


def replay_advice(
    project: Project, spec: TaskSpec, record: RunRecord, entry: str | None
) -> Improve:
    """Advice for one entry of the replay: the reference one unless `entry` names another."""
    if record.config.get("task_spec_hash") != spec_hash(spec):
        raise _invalid("This run cannot be checked.")  # the gate may have changed
    report = _read(record)
    name = report.reference if entry is None else entry
    seeds = [item for item in report.entries if item.name == name]
    if not seeds:
        raise _invalid("The replay has no entry with that name.")
    months = sorted(report.months)
    complete = bool(months) and all(
        item.state == "succeeded" and sorted(w.month for w in item.windows) == months
        for item in seeds
    )
    windows = [window for item in seeds for window in item.windows]
    try:
        for window in windows:
            check_counts(window)
        return advise(
            ReplayFacts(
                run_id=record.run_id,
                entry=name,
                pooled=pooled_counts(windows),
                complete=complete,
                n_months=len(months),
                n_seeds=len(seeds),
                n_settings_tried=report.n_settings_tried,
                max_accepted_error=Fraction(str(spec.gate.max_accepted_error)),
                coverage=spec.gate.coverage,
                isolation_tier=isolation_tier(project, spec.name),
                scorer_hash=scorer_hash(),
            )
        )
    except ValueError:
        raise _invalid("The counts of the replay report do not add up.") from None
