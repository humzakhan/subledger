"""The strict loader of `menu.yaml` (SPEC-018 section 1.4). Unknown names are refused."""

from functools import cache
from pathlib import Path
from typing import Final, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator

__all__ = ["SYMPTOMS", "Menu", "MenuOption", "SymptomRule", "load_menu", "parse_menu"]

SYMPTOMS: Final = (
    "new_values_held",
    "right_but_held",
    "confused_pair",
    "rare_label",
    "settings_used_up",
)
# The arguments and the `params` keys that a call of each operation may use.
_ARGUMENTS: Final[dict[str, frozenset[str]]] = {
    "run.start": frozenset({"rung", "lookup_first", "blend_rung"}),
    "replay.run": frozenset[str](),
}
_PARAMS: Final = frozenset(
    {"c_milli", "char_ngram_min", "char_ngram_max", "money_field", "date_field", "head"}
)
_STRICT: Final = ConfigDict(extra="forbid", frozen=True)


class SymptomRule(BaseModel):
    model_config = _STRICT

    min_rows: int = 0
    min_percent: int = Field(default=0, ge=0, le=100)
    max_train_rows: int = 0
    options: list[str]


class MenuOption(BaseModel):
    model_config = _STRICT

    summary: str
    who: Literal["agent", "person"]
    cost: Literal["minutes_cpu", "minutes_gpu", "person_time"]
    built: bool = True
    operation: str | None = None
    arguments: dict[str, JsonValue] = Field(default_factory=dict[str, JsonValue])
    params: dict[str, int | str] = Field(default_factory=dict[str, "int | str"])
    ranges: dict[str, tuple[int, int]] = Field(default_factory=dict[str, "tuple[int, int]"])

    @model_validator(mode="after")
    def _known(self) -> "MenuOption":
        if self.operation is None:
            if self.arguments or self.params or self.ranges:
                message = "an option with no operation takes no arguments"
                raise ValueError(message)
            if self.who == "agent" and self.built:
                message = "a built agent option needs an operation"
                raise ValueError(message)
            return self
        if self.operation not in _ARGUMENTS:
            message = "unknown operation"
            raise ValueError(message)
        unknown = set(self.arguments) - _ARGUMENTS[self.operation]
        if unknown or (set(self.params) | set(self.ranges)) - _PARAMS:
            message = "unknown parameter"
            raise ValueError(message)
        return self


class Menu(BaseModel):
    model_config = _STRICT

    version: Literal[1]
    symptoms: dict[str, SymptomRule]
    fallback: list[str]
    options: dict[str, MenuOption]

    @model_validator(mode="after")
    def _references(self) -> "Menu":
        if set(self.symptoms) - set(SYMPTOMS):
            message = "unknown symptom"
            raise ValueError(message)
        named = [*self.fallback, *(o for rule in self.symptoms.values() for o in rule.options)]
        if set(named) - set(self.options):
            message = "unknown option"
            raise ValueError(message)
        return self


def parse_menu(text: str) -> Menu:
    """Validate the text of a menu file. Raises `ValueError` on anything unknown."""
    return Menu.model_validate(yaml.safe_load(text))


@cache
def load_menu() -> Menu:
    return parse_menu(Path(__file__).with_name("menu.yaml").read_text(encoding="utf-8"))
