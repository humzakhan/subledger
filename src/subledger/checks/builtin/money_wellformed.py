"""`money_wellformed`: every amount is integer minor units with a known currency (REQ-005-10)."""

import json
from collections.abc import Iterator
from typing import ClassVar

from pydantic import BaseModel, ConfigDict

from subledger.checks.base import CheckContext, CheckResult, Target, failed, passed
from subledger.core.money import CURRENCY_EXPONENTS
from subledger.core.types import JsonValue
from subledger.taskspec.models import TaskSpec
from subledger.taskspec.schemas import MONEY_REF

__all__ = ["MoneyWellformed", "MoneyWellformedParams"]


class MoneyWellformedParams(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    fields: list[str] | None = None  # JSON pointers; default: every dict with `amount_minor`


def _amounts(value: JsonValue, path: str) -> Iterator[tuple[str, dict[str, JsonValue]]]:
    if isinstance(value, dict):
        if "amount_minor" in value:
            yield path, value
        for key, child in value.items():
            yield from _amounts(child, f"{path}/{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _amounts(child, f"{path}/{index}")


def _resolve(value: JsonValue, pointer: str) -> JsonValue:
    """Return what `pointer` names, or `None` when there is nothing there."""
    for raw in pointer.split("/")[1:]:
        token = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict):
            value = value.get(token)
        elif isinstance(value, list) and token.isdecimal() and int(token) < len(value):
            value = value[int(token)]
        else:
            return None
    return value


def _wellformed(money: JsonValue) -> bool:
    if not isinstance(money, dict):
        return False
    currency = money.get("currency")
    # `type`, not `isinstance`: a bool is an int, and is not an amount.
    return type(money.get("amount_minor")) is int and (
        isinstance(currency, str) and currency in CURRENCY_EXPONENTS
    )


class MoneyWellformed:
    name: ClassVar[str] = "money_wellformed"
    targets: ClassVar[frozenset[Target]] = frozenset(Target)
    ParamsModel: ClassVar[type[BaseModel]] = MoneyWellformedParams

    @classmethod
    def covers(cls, params: BaseModel, task: TaskSpec) -> frozenset[str]:
        fields = MoneyWellformedParams.model_validate(params).fields
        if fields is not None:
            return frozenset(pointer.split("/")[1] for pointer in fields if "/" in pointer)
        properties = task.output_schema.get("properties")
        if not isinstance(properties, dict):
            return frozenset()
        return frozenset(
            name for name, schema in properties.items() if MONEY_REF in json.dumps(schema)
        )

    @classmethod
    def required_tables(cls, params: BaseModel) -> frozenset[str]:
        return frozenset()

    def run(self, ctx: CheckContext) -> CheckResult:
        fields = MoneyWellformedParams.model_validate(ctx.params).fields
        found = (
            _amounts(ctx.value, "")
            if fields is None
            else ((pointer, _resolve(ctx.value, pointer)) for pointer in fields)
        )
        for pointer, money in found:
            if not _wellformed(money):
                return failed(self.name, ctx, "money_malformed", pointer)
        return passed(self.name, ctx)
