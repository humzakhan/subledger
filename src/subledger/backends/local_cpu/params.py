"""The `JobSpec.params` of `local-cpu` (SPEC-009 1.4), checked by the backend and by the worker."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Final, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    model_validator,
)

from subledger.backends.base import JobSpec
from subledger.backends.pairs import PAIR_LABELS
from subledger.core import ErrorCode, SubledgerError

__all__ = [
    "MatchParams",
    "PairLogregParams",
    "Params",
    "Settings",
    "load_match_params",
    "load_settings",
]

_LABELS = TypeAdapter(list[str])
_SHORTEST_PIECE: Final = 2


class Params(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    text_fields: str = Field(min_length=1)
    label_field: str = Field(min_length=1)
    labels_json: str
    payee_field: str = Field(min_length=1)
    max_accepted_error: str
    n_features_log2: int = Field(default=16, ge=1, le=24)
    ngram_max: int = Field(default=2, ge=1)
    c_milli: int = Field(default=1000, ge=1)
    max_iter: int = Field(default=200, ge=1)
    char_ngram_min: int = Field(default=0, ge=0, le=8)
    char_ngram_max: int = Field(default=0, ge=0, le=8)
    keep_accents: int = Field(default=0, ge=0, le=1)
    money_field: str | None = None
    date_field: str | None = None

    @model_validator(mode="after")
    def _char_range(self) -> Self:
        low, high = self.char_ngram_min, self.char_ngram_max
        if (low or high) and not _SHORTEST_PIECE <= low <= high:
            msg = "char_ngram_min and char_ngram_max are both 0, or 2 <= min <= max"
            raise ValueError(msg)
        return self


class PairLogregParams(BaseModel):
    """The keys of `pair_logreg`: pair rows with the answer `yes` or `no`."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    text_fields: str = Field(pattern="^query,document$")
    label_field: str = Field(pattern="^match$")
    labels_json: str
    max_accepted_error: str


class MatchParams(BaseModel):
    """The keys of `no_link` and `exact_rule`: the `shape_config` of the Match task."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    amount_field: str = Field(min_length=1)
    date_field: str = Field(min_length=1)
    text_fields: str = Field(min_length=1)
    unit_fields: str = Field(min_length=1)
    max_accepted_error: str


def load_match_params(job: JobSpec) -> MatchParams:
    """Raise `E_VALIDATION` when the params of a Match comparator job are not valid."""
    try:
        params = MatchParams.model_validate(job.params)
        limit = Fraction(params.max_accepted_error)
    except (ValidationError, ValueError, ZeroDivisionError) as err:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Job params are not valid.") from err
    if not 0 <= limit <= 1:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Job params are not valid.")
    return params


@dataclass(frozen=True, slots=True)
class Settings:
    params: Params | PairLogregParams
    text_fields: list[str]
    labels: list[str]


def load_settings(job: JobSpec) -> Settings:
    """Raise `E_VALIDATION` when the params of `job` are not valid."""
    pair = job.method == "pair_logreg"
    try:
        params = (PairLogregParams if pair else Params).model_validate(job.params)
        labels = _LABELS.validate_json(params.labels_json)
        limit = Fraction(params.max_accepted_error)
    except (ValidationError, ValueError, ZeroDivisionError) as err:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Job params are not valid.") from err
    if pair and labels != list(PAIR_LABELS):
        raise SubledgerError(ErrorCode.E_VALIDATION, "Job params are not valid.")
    if not labels or len(set(labels)) != len(labels) or not 0 <= limit <= 1:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Job params are not valid.")
    return Settings(params, params.text_fields.split(","), labels)
