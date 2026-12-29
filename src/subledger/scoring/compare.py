"""`eval.compare`: a finished run against another model on the same rows (REQ-007-47).

The other model ran elsewhere. The caller gives its answer for each row id. Only totals leave this
module: no row, no row id and no class name.
"""

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Final, Literal

from pydantic import BaseModel, ConfigDict

from subledger.backends.predictions import DEV_PREDICTIONS_FILE, read_dev_predictions
from subledger.backends.rows import read_rows
from subledger.backends.threshold import load_decision
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.fsio import atomic_write_text
from subledger.scoring.evaluator import (
    Evidence,
    EvidenceRow,
    Ready,
    classify_shape,
    holdout_evidence,
    payee_unit,
    ready_run,
    train_payee_keys,
)
from subledger.scoring.metrics import Scored, bootstrap_seed, increment, score_rung
from subledger.scoring.models import Increment, Metric
from subledger.scoring.receipt import artifact_dir

if TYPE_CHECKING:
    from subledger.storage.project import Project

__all__ = ["Comparison", "ReferenceAnswer", "compare", "eval_compare"]

_REFERENCE: Final = "reference"


@dataclass(frozen=True, slots=True)
class ReferenceAnswer:
    """What the other model said about one row, and whether it would file it unreviewed."""

    label: str | None
    accepted: bool


class ComparedModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    accuracy: Metric  # over every row
    coverage: Metric  # rows filed without review
    accuracy_when_filed: Metric


class ComparedRows(BaseModel):
    """Both models on one group of rows."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    n_rows: int
    candidate: ComparedModel
    reference: ComparedModel


class Comparison(BaseModel):
    """`beats_reference`: the run files more rows, and is right at least as often when it does."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    run_id: str
    task: str
    rung: str
    split: Literal["dev", "holdout"]
    evidence: Literal["dev", "smoke", "real"]
    beats_reference: bool
    all_rows: ComparedRows
    # Rows whose payee is, or is not, in the train split. None below gate.min_units payees.
    by_payee: dict[Literal["repeat", "new"], ComparedRows] | None
    difference: Increment  # the run minus the reference, per 100 rows


def _model(truths: list[str], scored: Scored, labels: list[str]) -> ComparedModel:
    row = score_rung(truths, scored, labels)
    return ComparedModel(
        accuracy=row.metrics["accuracy"],
        coverage=row.automation.achieved_coverage,
        accuracy_when_filed=row.metrics["accuracy_at_coverage"],
    )


def _pick(scored: Scored, rows: list[int]) -> Scored:
    return Scored(
        scored.rung,
        scored.threshold,
        [scored.predicted[i] for i in rows],
        [scored.accepted[i] for i in rows],
    )


def _rows(
    truths: list[str], candidate: Scored, reference: Scored, labels: list[str], rows: list[int]
) -> ComparedRows:
    chosen = [truths[i] for i in rows]
    return ComparedRows(
        n_rows=len(rows),
        candidate=_model(chosen, _pick(candidate, rows), labels),
        reference=_model(chosen, _pick(reference, rows), labels),
    )


def _beats(rows: ComparedRows) -> bool:
    """Exact integers: a rounded rate never decides."""
    ours, theirs = rows.candidate.accuracy_when_filed, rows.reference.accuracy_when_filed
    return ours.den > theirs.den and ours.num * theirs.den >= theirs.num * ours.den


def compare(evidence: Evidence, answers: Mapping[str, ReferenceAnswer]) -> Comparison:
    """Score both models on every row of `evidence`. `E_VALIDATION` unless all are answered."""
    if any(row.row_id not in answers for row in evidence.rows):
        raise SubledgerError(
            ErrorCode.E_VALIDATION,
            "The comparison file does not answer every row of the split.",
            "Use the rows, the columns and the mapping of the carve, with an answer on each row.",
        )
    given = [answers[row.row_id] for row in evidence.rows]
    reference = Scored(_REFERENCE, None, [a.label for a in given], [a.accepted for a in given])
    truths = [row.truth for row in evidence.rows]
    units = [row.unit for row in evidence.rows]
    repeat = [row.unit in evidence.train_keys for row in evidence.rows]
    every = _rows(truths, evidence.scored, reference, evidence.labels, list(range(len(truths))))
    difference = increment(
        truths,
        evidence.scored,
        reference,
        units,
        repeat,
        seed=evidence.seed,
        min_units=evidence.min_units,
        versus=_REFERENCE,
    )
    groups: dict[Literal["repeat", "new"], list[int]] = {
        "repeat": [i for i, seen in enumerate(repeat) if seen],
        "new": [i for i, seen in enumerate(repeat) if not seen],
    }
    return Comparison(
        run_id=evidence.run_id,
        task=evidence.task,
        rung=evidence.scored.rung,
        split=evidence.split,
        evidence=evidence.kind,
        beats_reference=_beats(every),
        all_rows=every,
        by_payee=None
        if difference.by_novelty is None
        else {
            name: _rows(truths, evidence.scored, reference, evidence.labels, rows)
            for name, rows in groups.items()
        },
        difference=difference,
    )


def _dev_evidence(ready: Ready) -> Evidence:
    run_dir, shape = ready.record.run_dir, classify_shape(ready)
    directory = artifact_dir(run_dir, ready.config.serving_rung)
    threshold = load_decision(directory).threshold
    rows = read_rows(run_dir / "inputs" / "dev.parquet", shape.label_field, shape.labels)
    predictions = read_dev_predictions(directory / DEV_PREDICTIONS_FILE)
    if [p.row_id for p in predictions] != [row.row_id for row in rows]:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Dev predictions and dev rows do not match.")
    return Evidence(
        run_id=ready.record.run_id,
        task=ready.charge.task,
        split="dev",
        kind="dev",
        rows=[
            EvidenceRow(
                row.row_id, row.label, payee_unit(row.row_id, row.inputs, shape.payee_field)
            )
            for row in rows
        ],
        scored=Scored.at_threshold(
            ready.config.serving_rung,
            [p.label for p in predictions],
            [p.confidence for p in predictions],
            threshold,
        ),
        labels=shape.labels,
        train_keys=train_payee_keys(run_dir, shape.payee_field),
        seed=bootstrap_seed(ready.config.dataset_hash),
        min_units=ready.gate.min_units,
    )


def eval_compare(  # noqa: PLR0913 - the run, the rows and the other model's answers
    project: "Project",
    task: str,
    run_id: str,
    split: Literal["dev", "holdout"],
    answers: Mapping[str, ReferenceAnswer],
    *,
    clock: Callable[[], datetime] | None = None,
) -> Comparison:
    """Compare on dev, or on the holdout for one holdout evaluation, and keep the totals.

    The result is written to `runs/<run_id>/comparison_<split>.json`.
    """
    ready = ready_run(project, task, run_id)
    evidence = (
        _dev_evidence(ready) if split == "dev" else holdout_evidence(project, ready, clock=clock)
    )
    result = compare(evidence, answers)
    text = json.dumps(result.model_dump(mode="json"), indent=2, sort_keys=True)
    atomic_write_text(ready.record.run_dir / f"comparison_{split}.json", text + "\n")
    return result
