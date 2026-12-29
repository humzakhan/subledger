"""Checks the params that name an input field, before any training (SPEC-017 section 1.1)."""

from collections.abc import Mapping
from typing import Final

from pydantic import JsonValue

from subledger.core import ErrorCode, SubledgerError
from subledger.taskspec.models import TaskSpec
from subledger.taskspec.schemas import MONEY_REF

__all__ = ["check_input_fields"]

_REF_SIBLINGS: Final = frozenset({"$ref", "description"})


def _is_money(prop: dict[str, JsonValue]) -> bool:
    return prop.get("$ref") == MONEY_REF and prop.keys() <= _REF_SIBLINGS


def _is_date(prop: dict[str, JsonValue]) -> bool:
    return prop.get("type") == "string" and prop.get("format") == "date"


def check_input_fields(spec: TaskSpec, params: Mapping[str, bool | int | str]) -> None:
    """`E_VALIDATION` when `money_field` or `date_field` names no input of that type."""
    properties = spec.input_schema.get("properties")
    named = properties if isinstance(properties, dict) else {}
    for key, kind, matches in (
        ("money_field", "money", _is_money),
        ("date_field", "date", _is_date),
    ):
        name = params.get(key)
        if name is None or name == "":
            continue
        prop = named.get(str(name))
        if not isinstance(prop, dict) or not matches(prop):
            # The message never quotes the value.
            raise SubledgerError(
                ErrorCode.E_VALIDATION, f"{key} must name a {kind} input property."
            )
