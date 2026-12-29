"""Case rows of a train or dev file, and the dev decision of a rung that returns links."""

import importlib
from collections.abc import Sequence
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError

from subledger.backends.links import (
    LinkCase,
    LinkOutput,
    accept_links,
    pair,
    select_link_threshold,
    touched_units,
    unit_lookup,
)
from subledger.backends.local_cpu.matching import case_records
from subledger.backends.threshold import Decision
from subledger.core import ErrorCode, JsonValue, SubledgerError
from subledger.shapes.match import match_units

__all__ = ["CaseRow", "link_case", "link_decision", "read_case_rows"]


@dataclass(frozen=True, slots=True)
class CaseRow:
    row_id: str
    inputs: dict[str, JsonValue]  # `case_id` and `records`: no link
    links: list[tuple[str, str]]  # the true links


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    case_id: str
    records: list[dict[str, JsonValue]]


class _Label(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    links: list[tuple[str, str]]


def read_case_rows(source: Path | bytes) -> list[CaseRow]:
    """Return the cases of a train or dev file, ordered by `row_id`."""
    parquet = importlib.import_module("pyarrow.parquet")
    records: list[dict[str, str]] = parquet.read_table(
        BytesIO(source) if isinstance(source, bytes) else source,
        columns=["row_id", "input_json", "label_json"],
        use_threads=False,
    ).to_pylist()
    rows: list[CaseRow] = []
    for record in sorted(records, key=lambda item: item["row_id"]):
        try:
            inputs = _Input.model_validate_json(record["input_json"])
            label = _Label.model_validate_json(record["label_json"])
        except ValidationError:
            raise SubledgerError(ErrorCode.E_VALIDATION, "A row is not a case.") from None
        rows.append(CaseRow(record["row_id"], inputs.model_dump(), label.links))
    return rows


def link_case(
    row_id: str,
    inputs: dict[str, JsonValue],
    links: Sequence[tuple[str, str]],
    unit_fields: Sequence[str],
) -> LinkCase:
    """The truth of one case, with the units of the shared rule."""
    truth = list(links)
    return LinkCase(row_id, truth, match_units(case_records(inputs), truth, unit_fields))


def link_decision(
    scored: Sequence[tuple[LinkCase, LinkOutput]], max_accepted_error: str
) -> Decision:
    """The threshold of the dev cases. `n_dev` counts units, `dev_accepted` the units that an
    accepted link touches, and `dev_errors` those that a wrong accepted link touches."""
    threshold = select_link_threshold(scored, max_accepted_error)
    n_units = accepted = errors = 0
    for case, output in scored:
        lookup = unit_lookup(case, output)
        truth = {pair(*link) for link in case.truth}
        found = accept_links(output, threshold).accepted
        touched, wrong = touched_units(found, truth, lookup)
        n_units += len(case.units)
        accepted += len(touched)
        errors += len(wrong)
    return Decision(
        threshold=threshold,
        max_accepted_error=max_accepted_error,
        n_dev=n_units,
        dev_accepted=accepted,
        dev_errors=errors,
    )
