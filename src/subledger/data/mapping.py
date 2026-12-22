"""Which source columns feed which properties (SPEC-006 section 1.2)."""

from collections.abc import Sequence

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.money import CURRENCY_EXPONENTS
from subledger.core.types import JsonValue
from subledger.data.models import ImportMapping, MoneySource

__all__ = ["check_mapping", "default_mapping", "is_money", "properties_of", "source_columns"]

_MONEY_REF = "#/$defs/money"


def properties_of(schema: dict[str, JsonValue]) -> dict[str, dict[str, JsonValue]]:
    """Return the property schemas of an object schema."""
    declared = schema.get("properties")
    if not isinstance(declared, dict):
        return {}
    return {name: value for name, value in declared.items() if isinstance(value, dict)}


def is_money(property_schema: dict[str, JsonValue]) -> bool:
    return property_schema.get("$ref") == _MONEY_REF


def default_mapping(
    input_schema: dict[str, JsonValue], output_schema: dict[str, JsonValue]
) -> ImportMapping:
    """Each property reads the column of its name. Money also reads `currency`."""
    return ImportMapping(
        inputs={
            name: MoneySource(amount_column=name, currency_column="currency")
            if is_money(schema)
            else name
            for name, schema in properties_of(input_schema).items()
        },
        labels={name: name for name in properties_of(output_schema)},
    )


def source_columns(source: str | MoneySource) -> list[str]:
    if isinstance(source, str):
        return [source]
    columns = [source.amount_column]
    if source.currency_column is not None:
        columns.append(source.currency_column)
    return columns


def _invalid(message: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, message)


def check_mapping(
    mapping: ImportMapping, input_schema: dict[str, JsonValue], columns: Sequence[str]
) -> list[str]:
    """Raise `E_VALIDATION` for a wrong mapping. Return the unmapped source columns."""
    declared = properties_of(input_schema)
    for name, source in mapping.inputs.items():
        money = isinstance(source, MoneySource)
        if name not in declared or is_money(declared[name]) is not money:
            raise _invalid(f"The mapping of input '{name}' does not fit the task's input schema.")
        if isinstance(source, MoneySource):
            if (source.currency_column is None) is (source.currency_const is None):
                raise _invalid(f"Input '{name}' needs a currency column or a constant, not both.")
            if (
                source.currency_const is not None
                and source.currency_const not in CURRENCY_EXPONENTS
            ):
                raise _invalid(f"Input '{name}' has an unknown currency constant.")
    inputs = {column for source in mapping.inputs.values() for column in source_columns(source)}
    labels = set(mapping.labels.values())
    if inputs & labels:
        names = ", ".join(sorted(inputs & labels))
        raise _invalid(f"mapping_target_leak: mapped as both input and label: {names}.")
    missing = sorted((inputs | labels) - set(columns))
    if missing:
        raise _invalid(f"Missing columns: {', '.join(missing)}.")
    return [column for column in columns if column not in inputs | labels]
