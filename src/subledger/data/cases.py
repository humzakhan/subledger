"""The Match case import: group source lines into cases, one row per case (SPEC-006 1.3a).

A case is accepted or quarantined whole. No message and no quarantine line holds a row value.
"""

from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.types import JsonValue
from subledger.data.dataset import DatasetRecord, Quarantined, make_record
from subledger.data.importer import (
    LineInput,
    SourceTable,
    Validated,
    check_float_money,
    input_reader,
    validate_rows,
)
from subledger.data.mapping import check_mapping, default_mapping
from subledger.data.models import ImportMapping
from subledger.shapes.enums import Shape
from subledger.shapes.match import LINKS_FIELD, RESERVED_PROPERTIES, match_units
from subledger.taskspec.models import TaskSpec

__all__ = ["CaseCounts", "case_counts", "row_date", "validate_cases", "validate_source"]

_CASE, _RECORD, _LINK = RESERVED_PROPERTIES
_NO_MATCH = "none"
_PAIR = 2  # one_to_one: a link joins exactly two records


@dataclass(frozen=True, slots=True)
class CaseCounts:
    n_records: int
    n_linked_units: int  # units that hold a true link


@dataclass(frozen=True, slots=True)
class _Line:
    """One source line of a case. None means that the cell is empty."""

    number: int
    case_id: str
    record_id: str | None
    link_id: str | None
    read: LineInput


@dataclass(frozen=True, slots=True, order=True)
class _Fault:
    """Ordered by source line, then by `rank`: the least is the one the quarantine names."""

    number: int
    rank: int
    reason: str
    field: str | None


def _cell(value: object) -> str | None:
    return None if value is None or value == "" else str(value)


def _records(input_obj: dict[str, JsonValue]) -> list[dict[str, JsonValue]]:
    records = input_obj.get("records")
    if not isinstance(records, list):
        return []
    return [record for record in records if isinstance(record, dict)]


def row_date(spec: TaskSpec, input_obj: dict[str, JsonValue]) -> str | None:
    """The date that a time split puts a row by. A case is dated by its latest record.

    None when the task names no `time_field` or the row holds none.
    """
    field = spec.split.time_field
    if field is None:
        return None
    holders = _records(input_obj) if spec.shape is Shape.MATCH else [input_obj]
    dates = [str(holder[field]) for holder in holders if field in holder]
    return max(dates, default=None)


def _links(label: dict[str, JsonValue]) -> list[list[str]]:
    links = label.get(LINKS_FIELD)
    if not isinstance(links, list):
        return []
    return [[str(item) for item in link] for link in links if isinstance(link, list)]


def case_counts(spec: TaskSpec, cases: Sequence[DatasetRecord]) -> CaseCounts:
    """Count the records of `cases` and their units that hold a true link (ADR-027)."""
    declared = spec.shape_config.get("unit_fields")
    unit_fields = [str(name) for name in declared] if isinstance(declared, list) else []
    n_records = 0
    n_linked = 0
    for case in cases:
        records = _records(case.input)
        links = _links(case.label)
        linked = {record_id for link in links for record_id in link}
        n_records += len(records)
        units = match_units(records, links, unit_fields)
        n_linked += sum(1 for unit in units if not linked.isdisjoint(unit))
    return CaseCounts(n_records, n_linked)


def _mapping_of(
    spec: TaskSpec, table: SourceTable, mapping: ImportMapping | None
) -> tuple[ImportMapping, list[str]]:
    """The mapping of the record properties, and the unused column names."""
    chosen = mapping or default_mapping(spec.input_schema, {})
    if chosen.labels:
        message = "A Match mapping has no labels: the links come from link_id."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    missing = [name for name in RESERVED_PROPERTIES if name not in table.columns]
    if missing:
        message = f"Missing columns: {', '.join(missing)}."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    # `link_id` is the label: naming it here refuses a mapping that reads it as an input.
    with_label = chosen.model_copy(update={"labels": {LINKS_FIELD: _LINK}})
    unmapped = check_mapping(with_label, spec.input_schema, table.columns)
    return chosen, [column for column in unmapped if column not in (_CASE, _RECORD)]


def _shared_links(lines: Sequence[_Line]) -> frozenset[str]:
    """The `link_id` values that two or more cases use."""
    cases: dict[str, set[str]] = {}
    for line in lines:
        if line.link_id is not None and line.link_id != _NO_MATCH:
            cases.setdefault(line.link_id, set()).add(line.case_id)
    return frozenset(link for link, found in cases.items() if len(found) > 1)


def _faults(lines: Sequence[_Line], shared: frozenset[str]) -> list[_Fault]:
    """Every fault of one case. `lines` are in source order."""
    found: list[_Fault] = []
    sizes = Counter(line.link_id for line in lines)
    seen: set[str] = set()
    for line in lines:
        if line.record_id is None:
            found.append(_Fault(line.number, 0, "schema_invalid", _RECORD))
        if line.read.reason is not None:
            found.append(_Fault(line.number, 1, line.read.reason, line.read.field))
        if line.link_id is None:
            found.append(_Fault(line.number, 2, "unreviewed", _LINK))
        if line.record_id is not None:
            if line.record_id in seen:
                found.append(_Fault(line.number, 3, "record_id_repeated", _RECORD))
            seen.add(line.record_id)
        if line.link_id not in (None, _NO_MATCH) and (
            sizes[line.link_id] != _PAIR or line.link_id in shared
        ):
            found.append(_Fault(line.number, 4, "link_invalid", _LINK))
    return found


def _case_row(spec: TaskSpec, case_id: str, lines: Sequence[_Line]) -> DatasetRecord:
    """The dataset row of a case with no fault. Nothing in it depends on the source order."""
    records: list[JsonValue] = []
    pairs: dict[str, list[str]] = {}
    for line in sorted(lines, key=lambda line: str(line.record_id)):
        record_id = str(line.record_id)
        records.append({"record_id": record_id, **line.read.input})
        if line.link_id is not None and line.link_id != _NO_MATCH:
            pairs.setdefault(line.link_id, []).append(record_id)
    links: list[JsonValue] = [list(pair) for pair in sorted(pairs.values())]
    return make_record(
        {"case_id": case_id, "records": records},
        {LINKS_FIELD: links},
        split="",
        group_by=spec.split.group_by,
        source_row=lines[0].number,
    )


def _read_lines(
    table: SourceTable, read: Callable[[dict[str, object]], LineInput]
) -> tuple[list[_Line], list[Quarantined]]:
    """The lines that name a case. A line with no `case_id` is quarantined alone."""
    lines: list[_Line] = []
    homeless: list[Quarantined] = []
    for number, row in enumerate(table.rows, start=1):
        case_id = _cell(row[_CASE])
        if case_id is None:
            homeless.append(Quarantined(number, "schema_invalid", _CASE))
            continue
        line = _Line(number, case_id, _cell(row[_RECORD]), _cell(row[_LINK]), read(row))
        lines.append(line)
    return lines, homeless


def validate_cases(spec: TaskSpec, table: SourceTable, mapping: ImportMapping | None) -> Validated:
    """Group the lines into cases and validate each case as a whole (REQ-006-29, 006-30)."""
    chosen, unmapped = _mapping_of(spec, table, mapping)
    check_float_money(table, chosen)
    lines, quarantine = _read_lines(table, input_reader(spec, chosen))
    cases: dict[str, list[_Line]] = {}
    for line in lines:
        cases.setdefault(line.case_id, []).append(line)
    shared = _shared_links(lines)
    records: list[DatasetRecord] = []
    for case_id, members in sorted(cases.items()):
        faults = _faults(members, shared)
        if not faults:
            try:
                records.append(_case_row(spec, case_id, members))
                continue
            except SubledgerError:  # a NaN or an absolute path under a path key
                faults = [_Fault(members[0].number, 0, "schema_invalid", None)]
        first = min(faults)
        quarantine.append(Quarantined(first.number, first.reason, first.field))
    quarantine.sort(key=lambda item: item.source_row)
    return Validated(records, quarantine, unmapped, len(table.rows), 0)


def validate_source(spec: TaskSpec, table: SourceTable, mapping: ImportMapping | None) -> Validated:
    """The rows of a source file: cases for a Match task, one per line for the others."""
    if spec.shape is Shape.MATCH:
        return validate_cases(spec, table, mapping)
    return validate_rows(spec, table, mapping)
