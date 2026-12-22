"""REQ-002-21: money-named model fields are never floats, and money modules never call float()."""

import importlib
import pkgutil
import re
import typing
from pathlib import Path

from pydantic import BaseModel

import subledger

MONEY_NAME = re.compile(r"amount|cost|price|budget|usd|balance|fee|total", re.IGNORECASE)
SRC = Path(subledger.__file__).resolve().parent


def mentions_float(annotation: object) -> bool:
    if annotation is float:
        return True
    return any(mentions_float(arg) for arg in typing.get_args(annotation))


def float_money_fields(models: list[type[BaseModel]]) -> list[str]:
    found: list[str] = []
    for model in models:
        for name, field in model.model_fields.items():
            if MONEY_NAME.search(name) and mentions_float(field.annotation):
                found.append(f"{model.__module__}.{model.__qualname__}.{name}")
    return found


def calls_float(source: str) -> bool:
    return "float(" in source


def all_models() -> list[type[BaseModel]]:
    models: list[type[BaseModel]] = []
    for info in pkgutil.walk_packages(subledger.__path__, "subledger."):
        module = importlib.import_module(info.name)
        for value in vars(module).values():
            is_model = isinstance(value, type) and issubclass(value, BaseModel)
            if is_model and value.__module__ == module.__name__:
                models.append(value)
    return models


def test_req_002_21_no_float_money_fields() -> None:
    """REQ-002-21: the whole package passes, and the lint does fail on a bad model and source."""
    models = all_models()
    assert any(m.__name__ == "Envelope" for m in models)  # the scan really sees the package
    assert float_money_fields(models) == []
    for relative in ("core/money.py", "jobs/budget.py"):
        assert not calls_float((SRC / relative).read_text(encoding="utf-8")), relative

    class BadModel(BaseModel):
        cost_usd: float
        total_amount: float | None = None
        accuracy: float = 0.0  # a metric: floats are allowed

    assert float_money_fields([BadModel]) == [
        f"{__name__}.test_req_002_21_no_float_money_fields.<locals>.BadModel.cost_usd",
        f"{__name__}.test_req_002_21_no_float_money_fields.<locals>.BadModel.total_amount",
    ]
    assert calls_float("x = float(y)")
