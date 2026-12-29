"""Case rows into the values the Match scorer takes, and the dev metrics of one rung.

A case row holds `{"case_id", "records"}` as input and `{"links"}` as label (SPEC-006 section
1.3a). The unit rules are `match_units` and `unit_value` of the Match shape. This module never
reads the holdout: `evaluator.py` passes its rows in.
"""

import json
from collections.abc import Callable, Hashable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, JsonValue, StrictStr

from subledger.backends.base import verify_manifest
from subledger.backends.links import LinkCase, LinkOutput, parse_link_output
from subledger.backends.registry import load_predictor
from subledger.backends.threshold import load_decision
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.scoring.match_metrics import MatchRung, score_match_rung
from subledger.scoring.models import DevMetrics
from subledger.shapes.match import LINKS_FIELD, match_units, unit_value

if TYPE_CHECKING:
    from subledger.backends.base import Predictor

__all__ = ["CaseRow", "MatchCases", "build_match_cases", "match_dev_metrics", "predict_links"]


class _Record(BaseModel):
    """The one key of a record that is read here; the others are the task's properties."""

    model_config = ConfigDict(extra="allow", frozen=True)

    record_id: StrictStr


class _Input(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    records: list[dict[str, JsonValue]]


class _Label(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    links: list[tuple[StrictStr, StrictStr]]


@dataclass(frozen=True, slots=True)
class CaseRow:
    """One case row: its ID, its input object and its label object."""

    row_id: str
    input: dict[str, JsonValue]
    label: dict[str, JsonValue]


@dataclass(frozen=True, slots=True)
class MatchCases:
    """One `LinkCase` for each row, in row order, with what the report and predictors need."""

    cases: list[LinkCase]
    inputs: list[dict[str, JsonValue]]  # the predictor inputs
    record_ids: list[list[str]]
    unit_values: dict[str, dict[str, Hashable]]  # case ID, record ID, `unit_value`


def build_match_cases(rows: Sequence[CaseRow], unit_fields: Sequence[str]) -> MatchCases:
    """Build one case per row. The row ID is the case ID, so it is unique among the rows."""
    built = MatchCases(cases=[], inputs=[], record_ids=[], unit_values={})
    for row in rows:
        records = _Input.model_validate(row.input).records
        links = _Label.model_validate({LINKS_FIELD: row.label.get(LINKS_FIELD)}).links
        ids = [_Record.model_validate(record).record_id for record in records]
        units = match_units(records, links, unit_fields)
        built.cases.append(LinkCase(case_id=row.row_id, truth=links, units=units))
        built.inputs.append(row.input)
        built.record_ids.append(ids)
        values = (
            (key, unit_value(rec, unit_fields)) for key, rec in zip(ids, records, strict=True)
        )
        built.unit_values[row.row_id] = {key: value for key, value in values if value is not None}
    return built


def predict_links(predictor: "Predictor", built: MatchCases) -> list[LinkOutput]:
    """Run a predictor on the cases. Any output outside SPEC-007 section 1.2a is `E_INTERNAL`."""
    outputs = predictor.predict(built.inputs)
    if len(outputs) != len(built.inputs):
        raise SubledgerError(ErrorCode.E_INTERNAL, "A predictor returned the wrong case count.")
    return [
        parse_link_output(output, ids)
        for output, ids in zip(outputs, built.record_ids, strict=True)
    ]


def match_dev_metrics(
    rung: str,
    artifact_dir: Path,
    dev_path: Path,
    unit_fields: Sequence[str],
    *,
    load: "Callable[[Path], Predictor] | None" = None,
) -> DevMetrics:
    """Run one rung on the cases of `dev.parquet` and score it (never the holdout).

    The threshold comes from `decision.json`. `dev_correct` and `n_dev` are the numerator and
    denominator of `unit_recall`, so they count units with a true link.
    """
    import duckdb  # noqa: PLC0415 - heavy, loaded only when needed

    if verify_manifest(artifact_dir).output_kind != "links":
        raise SubledgerError(ErrorCode.E_VALIDATION, f"The artifact of {rung} returns no links.")
    threshold = load_decision(artifact_dir).threshold
    with duckdb.connect() as db:
        found = db.execute(
            "SELECT row_id, input_json, label_json FROM read_parquet(?) ORDER BY row_id",
            [str(dev_path)],
        ).fetchall()
    rows = [
        CaseRow(str(row_id), json.loads(str(value)), json.loads(str(label)))
        for row_id, value, label in found
    ]
    built = build_match_cases(rows, unit_fields)
    outputs = predict_links((load or load_predictor)(artifact_dir), built)
    scored = score_match_rung(built.cases, MatchRung(rung, threshold, outputs))
    recall = scored.metrics["unit_recall"]
    return DevMetrics(
        rung=rung,
        n_dev=recall.den,
        dev_correct=recall.num,
        threshold=threshold,
        metrics=scored.metrics,
        automation=scored.automation,
    )
