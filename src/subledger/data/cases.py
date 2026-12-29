"""The Match case import: group source lines into cases, one row per case (SPEC-006 1.3a).

A case is accepted or quarantined whole. No message and no quarantine line holds a row value.
"""

import math
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import content_id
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
from subledger.data.mapping import check_mapping, default_mapping, source_columns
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
    """One source line of a case. None means a `record_id` or `link_id` with no value."""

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
    """The ID in a cell as it is written. None for an empty or blank cell, for a NaN, and for a
    JSON array or object, which is never read as text."""
    if value is None or isinstance(value, list | dict):
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    text = str(value)
    return text if text.strip() else None


def _padded(text: str) -> bool:
    """An ID is never trimmed, so one with a space at either end is refused."""
    return text != text.strip()


def _storable(input_obj: dict[str, JsonValue]) -> bool:
    """False for a NaN or an absolute path under a path key: a row cannot hold them."""
    try:
        content_id("in", input_obj)
    except SubledgerError:
        return False
    return True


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
    unmapped = check_mapping(chosen, spec.input_schema, table.columns)
    used = {column for source in chosen.inputs.values() for column in source_columns(source)}
    leaked = [name for name in RESERVED_PROPERTIES if name in used]
    if leaked:
        # They group and label the cases: none of them is a record property.
        message = f"mapping_target_leak: mapped as an input: {', '.join(leaked)}."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    return chosen, [column for column in unmapped if column not in RESERVED_PROPERTIES]


def _shared(uses: Iterable[tuple[str | None, str]]) -> frozenset[str]:
    """The values that two or more cases use. `uses` holds (value, case_id) pairs."""
    cases: dict[str, set[str]] = {}
    for value, case_id in uses:
        if value is not None:
            cases.setdefault(value, set()).add(case_id)
    return frozenset(value for value, found in cases.items() if len(found) > 1)


def _faults(
    lines: Sequence[_Line], shared_records: frozenset[str], shared_links: frozenset[str]
) -> list[_Fault]:
    """Every fault of one case. `lines` are in source order."""
    found: list[_Fault] = []
    sizes = Counter(line.link_id for line in lines)
    seen: set[str] = set()
    for line in lines:
        if line.record_id is None:
            found.append(_Fault(line.number, 0, "schema_invalid", _RECORD))
        if line.read.reason is not None:
            found.append(_Fault(line.number, 1, line.read.reason, line.read.field))
        elif not _storable(line.read.input):
            found.append(_Fault(line.number, 1, "schema_invalid", None))
        if line.link_id is None:
            found.append(_Fault(line.number, 2, "unreviewed", _LINK))
        if line.record_id is not None:
            if line.record_id in seen or line.record_id in shared_records:
                found.append(_Fault(line.number, 3, "record_id_repeated", _RECORD))
            seen.add(line.record_id)
        if line.link_id not in (None, _NO_MATCH) and (
            _padded(line.link_id)
            or line.link_id.lower() == _NO_MATCH  # `none` misspelt, not a link
            or sizes[line.link_id] != _PAIR
            or line.link_id in shared_links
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


def _read_lines(table: SourceTable, read: Callable[[dict[str, object]], LineInput]) -> list[_Line]:
    """The lines of the file.

    A `case_id` that is empty, blank or padded refuses the file: a case would be incomplete.
    """
    lines: list[_Line] = []
    for number, row in enumerate(table.rows, start=1):
        case_id = _cell(row[_CASE])
        if case_id is None or _padded(case_id):
            message = f"case_id is empty, blank, padded or not one value on data row {number}."
            raise SubledgerError(ErrorCode.E_VALIDATION, message)
        record_id = _cell(row[_RECORD])
        if record_id is not None and _padded(record_id):
            record_id = None
        line = read(row)
        if isinstance(row[_LINK], list | dict):  # not "unreviewed": the line holds something
            line = LineInput(line.input, "schema_invalid", _LINK)
        lines.append(_Line(number, case_id, record_id, _cell(row[_LINK]), line))
    return lines


def validate_cases(spec: TaskSpec, table: SourceTable, mapping: ImportMapping | None) -> Validated:
    """Group the lines into cases and validate each case as a whole (REQ-006-29, 006-30)."""
    chosen, unmapped = _mapping_of(spec, table, mapping)
    check_float_money(table, chosen)
    lines = _read_lines(table, input_reader(spec, chosen))
    cases: dict[str, list[_Line]] = {}
    for line in lines:
        cases.setdefault(line.case_id, []).append(line)
    shared_records = _shared((line.record_id, line.case_id) for line in lines)
    links = ((line.link_id, line.case_id) for line in lines if line.link_id != _NO_MATCH)
    shared_links = _shared(links)
    records: list[DatasetRecord] = []
    quarantine: list[Quarantined] = []
    for case_id, members in sorted(cases.items()):
        faults = _faults(members, shared_records, shared_links)
        if faults:
            first = min(faults)
            quarantine.append(Quarantined(first.number, first.reason, first.field))
        else:
            records.append(_case_row(spec, case_id, members))
    quarantine.sort(key=lambda item: item.source_row)
    return Validated(records, quarantine, unmapped, len(table.rows), 0)


def validate_source(spec: TaskSpec, table: SourceTable, mapping: ImportMapping | None) -> Validated:
    """The rows of a source file: cases for a Match task, one per line for the others."""
    if spec.shape is Shape.MATCH:
        return validate_cases(spec, table, mapping)
    return validate_rows(spec, table, mapping)
