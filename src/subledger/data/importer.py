"""Read a source file and run the per-row pipeline (SPEC-006 section 1.3)."""

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Final

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError as SchemaError

from subledger.checks.base import CheckStatus, Target
from subledger.checks.runner import CheckItem, run_checks
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.inputs import open_caller_file
from subledger.core.money import parse_amount
from subledger.core.types import JsonValue
from subledger.data.csv_bytes import CsvError, read_csv_bytes
from subledger.data.dataset import DatasetRecord, Quarantined, make_record
from subledger.data.jsonl_bytes import JsonlError, read_jsonl_bytes
from subledger.data.mapping import check_mapping, default_mapping, properties_of
from subledger.data.models import ImportMapping, MoneySource
from subledger.storage.parquet import ParquetError, read_parquet
from subledger.storage.project import Project
from subledger.taskspec.models import TaskSpec
from subledger.taskspec.schemas import strict_validator

__all__ = [
    "LineInput",
    "SourceTable",
    "Validated",
    "check_float_money",
    "input_reader",
    "read_caller_bytes",
    "read_caller_source",
    "read_source",
    "read_source_bytes",
    "validate_rows",
]

_ISO_DATE: Final = re.compile(r"\d{4}-\d{2}-\d{2}")
_INTEGER: Final = re.compile(r"-?\d+")
_DECIMAL: Final = re.compile(r"-?\d+(\.\d+)?")


@dataclass(frozen=True, slots=True)
class SourceTable:
    columns: list[str]
    float_columns: frozenset[str]
    rows: list[dict[str, object]]


@dataclass(frozen=True, slots=True)
class Validated:
    """Accepted rows (split not yet assigned), rejected rows and the unused column names."""

    records: list[DatasetRecord]
    quarantine: list[Quarantined]
    unmapped: list[str]
    n_source_rows: int
    n_duplicates_dropped: int


def _invalid(message: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, message)


def _read_csv(content: bytes) -> SourceTable:
    try:
        columns, values = read_csv_bytes(content)
    except CsvError as err:
        raise _invalid(str(err)) from err
    rows = [dict(zip(columns, row, strict=True)) for row in values]
    return SourceTable(columns, frozenset(), rows)


def _read_parquet(content: bytes) -> SourceTable:
    try:
        table = read_parquet(content)
    except ParquetError as err:
        raise _invalid("The file is not a readable Parquet file.") from err
    return SourceTable(table.columns, table.float_columns, table.rows)


def _read_jsonl(content: bytes) -> SourceTable:
    try:
        columns, rows = read_jsonl_bytes(content)
    except JsonlError as err:
        raise _invalid(str(err)) from err
    floats = {name for row in rows for name, value in row.items() if isinstance(value, float)}
    return SourceTable(columns, frozenset(floats), rows)


def read_source(path: Path) -> SourceTable:
    """Read a `.csv`, `.jsonl` or `.parquet` file. Any other suffix is `E_VALIDATION`."""
    if not path.is_file():
        raise _invalid("The source file does not exist.")
    return read_source_bytes(path.read_bytes(), path.suffix.lower())


def read_source_bytes(content: bytes, suffix: str) -> SourceTable:
    """Parse bytes that were already opened, in memory: no copy of them is written."""
    if suffix == ".csv":
        return _read_csv(content)
    if suffix == ".jsonl":
        return _read_jsonl(content)
    if suffix == ".parquet":
        return _read_parquet(content)
    raise _invalid("The source file must be .csv, .jsonl or .parquet.")


def read_caller_bytes(path: Path, project: Project) -> bytes:
    """Read a caller-named source file once, through `open_caller_file` (REQ-001-37)."""
    try:
        with open_caller_file(path, project.root, store=project.protected().root) as handle:
            return handle.read()
    except OSError:
        raise _invalid("The source file does not exist.") from None


def read_caller_source(path: Path, project: Project) -> tuple[bytes, SourceTable]:
    """The bytes of a caller-named source file and its rows."""
    content = read_caller_bytes(path, project)
    return content, read_source_bytes(content, path.suffix.lower())


def _from_text(value: str, kind: JsonValue) -> JsonValue:
    if kind == "integer" and _INTEGER.fullmatch(value):
        return int(value)
    if kind == "number" and _DECIMAL.fullmatch(value):
        return float(value)
    if kind == "boolean" and value in {"true", "false"}:
        return value == "true"
    return value


def _coerce(value: object, schema: dict[str, JsonValue]) -> JsonValue:
    """Turn a source cell into the JSON type the schema names. A misfit stays as it is."""
    kind = schema.get("type")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        value = str(value)
    if isinstance(value, str):
        return _from_text(value, kind)
    if isinstance(value, int) and not isinstance(value, bool) and kind == "string":
        return str(value)
    if isinstance(value, bool | int | float):
        return value
    return str(value)


def _is_empty(value: object) -> bool:
    return value is None or value == ""


def _money(row: dict[str, object], source: MoneySource) -> JsonValue:
    """Return `{amount_minor, currency}`. `SubledgerError` when the amount cannot be parsed."""
    raw = row[source.amount_column]
    currency = source.currency_const
    if source.currency_column is not None:
        cell = row[source.currency_column]
        currency = None if cell is None else str(cell).strip()
    if _is_empty(raw) or not currency:
        raise _invalid("Amount or currency is empty.")
    amount = parse_amount(str(raw), currency, decimal=source.decimal)
    return {"amount_minor": amount, "currency": currency}


def _failed_property(error: SchemaError) -> str | None:
    """Name the property that failed. Names come from the schema, never from a value."""
    if error.absolute_path:
        return str(error.absolute_path[0])
    required = error.validator_value
    instance = error.instance
    if error.validator == "required" and isinstance(required, list) and isinstance(instance, dict):
        return next((str(name) for name in required if name not in instance), None)  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType] - untyped jsonschema data
    return None


def _validator(schema: dict[str, JsonValue]) -> Draft202012Validator:
    """The strict validator (a float is never an integer) with format checks on."""
    return type(strict_validator(schema))(schema, format_checker=FormatChecker())


def _first_failure(validator: Draft202012Validator, value: JsonValue) -> str | None:
    """Return None when `value` is valid, else the failed property name (or "")."""
    errors: Iterator[SchemaError] = validator.iter_errors(value)  # pyright: ignore[reportUnknownMemberType] - jsonschema stubs
    failed = sorted(_failed_property(error) or "" for error in errors)
    return failed[0] if failed else None


def _date_is_valid(value: JsonValue) -> bool:
    if not isinstance(value, str) or not _ISO_DATE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _float_money(column: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_MONEY_FLOAT, f"Column '{column}' has a float type.")


def check_float_money(table: SourceTable, mapping: ImportMapping) -> None:
    for source in mapping.inputs.values():
        if isinstance(source, MoneySource) and source.amount_column in table.float_columns:
            raise _float_money(source.amount_column)


def _inputs(
    row: dict[str, object],
    mapping: ImportMapping,
    properties: dict[str, dict[str, JsonValue]],
    required: list[JsonValue],
) -> tuple[dict[str, JsonValue], str | None]:
    """Build the input object. The second value names a money field that could not be parsed."""
    found: dict[str, JsonValue] = {}
    unparsable: str | None = None
    for name, source in mapping.inputs.items():
        if isinstance(source, MoneySource):
            if _is_empty(row[source.amount_column]) and name not in required:
                continue
            # The column type can hide a float, so the cell is checked too.
            if isinstance(row[source.amount_column], float):
                raise _float_money(source.amount_column)
            try:
                found[name] = _money(row, source)
            except SubledgerError:
                unparsable = name
        elif not _is_empty(row[source]):
            found[name] = _coerce(row[source], properties.get(name, {}))
    return found, unparsable


def _mapped_columns(mapping: ImportMapping) -> set[str]:
    columns = set(mapping.labels.values())
    for source in mapping.inputs.values():
        if isinstance(source, MoneySource):
            columns |= {source.amount_column, source.currency_column or source.amount_column}
        else:
            columns.add(source)
    return columns


def _label_rejections(spec: TaskSpec, items: list[CheckItem]) -> dict[int, Quarantined]:
    """Run the task's `label` checks over all the rows at once, by source row number."""
    checked, _ = run_checks(spec, Target.LABEL, items, {})
    rejected: dict[int, Quarantined] = {}
    for row in checked:
        for result in row.results:
            if result.status is CheckStatus.FAIL and result.code is not None:
                field = result.field.split("/")[1] if result.field else None
                number = int(row.row_ref)
                rejected[number] = Quarantined(number, result.code, field)
                break
    return rejected


@dataclass(frozen=True, slots=True)
class LineInput:
    """The input object of one source line. `reason` is None when it is valid, else a
    quarantine reason and, in `field`, a property name."""

    input: dict[str, JsonValue]
    reason: str | None = None
    field: str | None = None


def input_reader(
    spec: TaskSpec, mapping: ImportMapping
) -> Callable[[dict[str, object]], LineInput]:
    """Return the function that maps, parses and validates the input of a source line."""
    properties = properties_of(spec.input_schema)
    required = spec.input_schema.get("required")
    required_names = required if isinstance(required, list) else []
    validator = _validator(spec.input_schema)
    time_field = spec.split.time_field if spec.split.method == "time" else None
    mapped = _mapped_columns(mapping)

    def read(row: dict[str, object]) -> LineInput:
        if any(isinstance(row[name], list | dict) for name in mapped):  # never read as text
            return LineInput({}, "schema_invalid")
        input_obj, unparsable = _inputs(row, mapping, properties, required_names)
        if unparsable is not None:
            return LineInput(input_obj, "amount_unparsable", unparsable)
        failed = _first_failure(validator, input_obj)
        if failed is None and time_field and not _date_is_valid(input_obj.get(time_field)):
            failed = time_field
        if failed is not None:
            return LineInput(input_obj, "schema_invalid", failed or None)
        return LineInput(input_obj)

    return read


def _distinct(
    accepted: list[DatasetRecord], quarantine: list[Quarantined]
) -> tuple[list[DatasetRecord], int]:
    """Drop and count exact duplicates. Quarantine every row of an input with two labels."""
    labels_of: dict[str, set[str]] = {}
    for record in accepted:
        labels_of.setdefault(record.input_hash, set()).add(record.label_hash)
    records: dict[str, DatasetRecord] = {}
    n_duplicates = 0
    for record in accepted:
        if len(labels_of[record.input_hash]) > 1:
            quarantine.append(Quarantined(record.source_row, "label_conflict", None))
        elif record.row_id in records:
            n_duplicates += 1
        else:
            records[record.row_id] = record
    return list(records.values()), n_duplicates


def validate_rows(spec: TaskSpec, table: SourceTable, mapping: ImportMapping | None) -> Validated:
    """Map, parse, validate and identify every row.

    A row whose label fails a check is quarantined under the code of the first failing check
    (REQ-006-05). Exact duplicates are dropped and counted, and every row of an input with two
    labels is quarantined as `label_conflict` (REQ-006-06).
    """
    chosen = mapping or default_mapping(spec.input_schema, spec.output_schema)
    unmapped = check_mapping(chosen, spec.input_schema, table.columns)
    check_float_money(table, chosen)
    output_properties = properties_of(spec.output_schema)
    read = input_reader(spec, chosen)

    parsed: list[CheckItem] = []  # the rows that fit `input_schema`
    quarantine: list[Quarantined] = []
    for number, row in enumerate(table.rows, start=1):
        line = read(row)
        if line.reason is not None:
            quarantine.append(Quarantined(number, line.reason, line.field))
            continue
        label = {
            name: _coerce(row[column], output_properties.get(name, {}))
            for name, column in chosen.labels.items()
            if not _is_empty(row[column])
        }
        parsed.append(CheckItem(row_ref=str(number), input=line.input, value=label))

    rejections = _label_rejections(spec, parsed)
    accepted: list[DatasetRecord] = []
    for item in parsed:
        number = int(item.row_ref)
        if number in rejections:
            quarantine.append(rejections[number])
            continue
        try:
            record = make_record(
                item.input, item.value, split="", group_by=spec.split.group_by, source_row=number
            )
        except SubledgerError:  # a NaN or an absolute path under a path key
            quarantine.append(Quarantined(number, "schema_invalid", None))
            continue
        accepted.append(record)

    records, n_duplicates = _distinct(accepted, quarantine)
    quarantine.sort(key=lambda item: item.source_row)
    return Validated(records, quarantine, unmapped, len(table.rows), n_duplicates)
