"""The `JobSpec.params` of `local-cpu` (SPEC-009 1.4), checked by the backend and by the worker."""

from dataclasses import dataclass
from fractions import Fraction

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from subledger.backends.base import JobSpec
from subledger.core import ErrorCode, SubledgerError

__all__ = ["Params", "Settings", "load_settings"]

_LABELS = TypeAdapter(list[str])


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


@dataclass(frozen=True, slots=True)
class Settings:
    params: Params
    text_fields: list[str]
    labels: list[str]


def load_settings(job: JobSpec) -> Settings:
    """Raise `E_VALIDATION` when the params of `job` are not valid."""
    try:
        params = Params.model_validate(job.params)
        labels = _LABELS.validate_json(params.labels_json)
        limit = Fraction(params.max_accepted_error)
    except (ValidationError, ValueError, ZeroDivisionError) as err:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Job params are not valid.") from err
    if not labels or len(set(labels)) != len(labels) or not 0 <= limit <= 1:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Job params are not valid.")
    return Settings(params, params.text_fields.split(","), labels)
