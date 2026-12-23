"""Read a source file and run the per-row pipeline (SPEC-006 section 1.3)."""

import re
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Final

import duckdb
from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError as SchemaError

from subledger.checks.base import CheckStatus, Target
from subledger.checks.runner import CheckItem, run_checks
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.inputs import open_caller_file
from subledger.core.money import parse_amount
from subledger.core.types import JsonValue
from subledger.data.dataset import DatasetRecord, Quarantined, make_record
from subledger.data.mapping import check_mapping, default_mapping, properties_of
from subledger.data.models import ImportMapping, MoneySource
from subledger.storage.parquet import ParquetError, read_parquet
from subledger.taskspec.models import TaskSpec
from subledger.taskspec.schemas import strict_validator

__all__ = [
    "SourceTable",
    "Validated",
    "check_float_money",
    "read_caller_source",
    "read_source",
    "validate_rows",
]

_GLOB_ESCAPES: Final = str.maketrans({"[": "[[]", "*": "[*]", "?": "[?]"})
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


def _read_csv(path: Path) -> SourceTable:
    if not path.read_bytes().removeprefix(b"\xef\xbb\xbf").strip():
        raise _invalid("The CSV file has no header row.")
    # DuckDB reads a path as a glob pattern, even when a file has that exact name.
    con = duckdb.connect()
    try:
        cursor = con.execute(
            "SELECT * FROM read_csv(?, header = true, all_varchar = true, delim = ',', "
            "quote = '\"', escape = '\"')",
            [str(path).translate(_GLOB_ESCAPES)],
        )
        columns = [str(item[0]) for item in cursor.description or []]
        values = cursor.fetchall()
    except duckdb.Error as err:
        # DuckDB's message quotes the offending line, so it is not passed on.
        raise _invalid("The file is not a readable UTF-8 CSV with a header row.") from err
    finally:
        con.close()
    rows = [dict(zip(columns, row, strict=True)) for row in values]
    return SourceTable(columns, frozenset(), rows)


def _read_parquet(path: Path) -> SourceTable:
    try:
        table = read_parquet(path)
    except ParquetError as err:
        raise _invalid("The file is not a readable Parquet file.") from err
    return SourceTable(table.columns, table.float_columns, table.rows)


def read_source(path: Path) -> SourceTable:
    """Read a `.csv` or `.parquet` file. Any other suffix is `E_VALIDATION`."""
    if not path.is_file():
        raise _invalid("The source file does not exist.")
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return _read_csv(path)
    if suffix == ".parquet":
        return _read_parquet(path)
    raise _invalid("The source file must be .csv or .parquet.")


def read_caller_source(path: Path, root: Path) -> tuple[bytes, SourceTable]:
    """Read a caller-named source file once, through `open_caller_file` (REQ-001-37).

    The rows are read from a private copy of the bytes that were opened, so what is parsed is
    what was checked and hashed.
    """
    try:
        with open_caller_file(path, root) as handle:
            content = handle.read()
    except OSError:
        raise _invalid("The source file does not exist.") from None
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder) / f"source{path.suffix.lower()}"
        copy.write_bytes(content)
        return content, read_source(copy)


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


def _label_rejection(
    spec: TaskSpec, number: int, input_obj: dict[str, JsonValue], label: dict[str, JsonValue]
) -> Quarantined | None:
    """Run the task's `label` checks on one row."""
    item = CheckItem(row_ref=str(number), input=input_obj, value=label)
    rows, _ = run_checks(spec, Target.LABEL, [item], {})
    for result in rows[0].results:
        if result.status is CheckStatus.FAIL and result.code is not None:
            field = result.field.split("/")[1] if result.field else None
            return Quarantined(number, result.code, field)
    return None


def validate_rows(spec: TaskSpec, table: SourceTable, mapping: ImportMapping | None) -> Validated:
    """Map, parse, validate and identify every row.

    A row whose label fails a check is quarantined under the code of the first failing check
    (REQ-006-05). Exact duplicates are dropped and counted, and every row of an input with two
    labels is quarantined as `label_conflict` (REQ-006-06).
    """
    chosen = mapping or default_mapping(spec.input_schema, spec.output_schema)
    unmapped = check_mapping(chosen, spec.input_schema, table.columns)
    check_float_money(table, chosen)
    input_properties = properties_of(spec.input_schema)
    output_properties = properties_of(spec.output_schema)
    required = spec.input_schema.get("required")
    required_names = required if isinstance(required, list) else []
    input_validator = _validator(spec.input_schema)
    time_field = spec.split.time_field if spec.split.method == "time" else None

    accepted: list[DatasetRecord] = []
    quarantine: list[Quarantined] = []
    for number, row in enumerate(table.rows, start=1):
        input_obj, unparsable = _inputs(row, chosen, input_properties, required_names)
        if unparsable is not None:
            quarantine.append(Quarantined(number, "amount_unparsable", unparsable))
            continue
        label = {
            name: _coerce(row[column], output_properties.get(name, {}))
            for name, column in chosen.labels.items()
            if not _is_empty(row[column])
        }
        failed = _first_failure(input_validator, input_obj)
        if failed is None and time_field and not _date_is_valid(input_obj.get(time_field)):
            failed = time_field
        if failed is not None:
            quarantine.append(Quarantined(number, "schema_invalid", failed or None))
            continue
        rejected = _label_rejection(spec, number, input_obj, label)
        if rejected is not None:
            quarantine.append(rejected)
            continue
        try:
            record = make_record(
                input_obj, label, split="", group_by=spec.split.group_by, source_row=number
            )
        except SubledgerError:  # a NaN or an absolute path under a path key
            quarantine.append(Quarantined(number, "schema_invalid", None))
            continue
        accepted.append(record)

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
    quarantine.sort(key=lambda item: item.source_row)
    return Validated(list(records.values()), quarantine, unmapped, len(table.rows), n_duplicates)
