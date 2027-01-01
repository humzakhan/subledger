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

    index: int
    name: str
    rung: str
    seed: int
    settings_hash: str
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


class _Configured(BaseModel):
    """One entry as the run config holds it."""

    name: str | None = None
    rung: str
    seed: int
    category_rerank: str | None = None
    rerank_confidence: str | None = None


class _Settings(BaseModel):
    reference: str


class _Config(BaseModel):
    """The fields of a replay run config that its report must repeat."""

    dataset_hash: str
    file_sha256: str
    settings: _Settings
    entries: list[_Configured]
    settings_hashes: list[str]


def _invalid(message: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, message)


def _matches(report: _Report, record: RunRecord) -> bool:
    """Whether the report is that of this run and its config. Anything unclear is a no."""
    try:
        config = _Config.model_validate(record.config)
    except ValidationError:
        return False
    if len(config.entries) != len(config.settings_hashes):
        return False
    pairs = zip(config.entries, config.settings_hashes, strict=True)
    expected = [
        (index, item.name or f"entry-{index}", item.rung, item.seed, settings)
        for index, (item, settings) in enumerate(pairs, start=1)
    ]
    found = [(e.index, e.name, e.rung, e.seed, e.settings_hash) for e in report.entries]
    run = (report.run_id, report.task, report.dataset_hash, report.file_sha256, report.reference)
    return (
        run
        == (
            record.run_id,
            record.task,
            config.dataset_hash,
            config.file_sha256,
            config.settings.reference,
        )
        and found == expected
        and all(w.seed == e.seed for e in report.entries for w in e.windows)
    )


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
    if not _matches(report, record):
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
    configured = _Config.model_validate(record.config).entries  # `_matches` accepted it
    chosen = [configured[item.index - 1] for item in seeds]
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
                current_isolation_tier=isolation_tier(project, spec.name),
                current_scorer_hash=scorer_hash(),
                uncalibrated_rerank=all(
                    item.category_rerank == "qwen3_4b_fp16_v1" and item.rerank_confidence is None
                    for item in chosen
                ),
            )
        )
    except ValueError:
        raise _invalid("The counts of the replay report do not add up.") from None
