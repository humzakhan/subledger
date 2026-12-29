"""The `JobSpec.params` of the torch backends, checked by the backend and by the worker."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from subledger.backends.base import JobSpec
from subledger.core import ErrorCode, SubledgerError

__all__ = ["Params", "Settings", "load_settings"]

_LABELS = TypeAdapter(list[str])


class Params(BaseModel):
    """The task keys of SPEC-009 1.4 plus the training keys. No floats: the learning rate is in
    millionths and the regularisation in thousandths."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    text_fields: str = Field(min_length=1)
    label_field: str = Field(min_length=1)
    labels_json: str
    payee_field: str = Field(min_length=1)  # part of every Classify job; not used here
    max_accepted_error: str
    max_length: int = Field(default=256, ge=16, le=4096)  # tokens per row
    batch_size: int = Field(default=8, ge=1, le=256)
    c_milli: int = Field(default=10_000, ge=1)  # embedding_head: C = c_milli / 1000
    max_iter: int = Field(default=200, ge=1)  # embedding_head
    head: Literal["logreg", "neighbours"] = "logreg"  # embedding_head
    neighbours_k: int = Field(default=5, ge=1, le=50)  # embedding_head, head=neighbours
    epochs: int = Field(default=3, ge=1, le=100)  # lora
    learning_rate_micro: int = Field(default=200, ge=1, le=100_000)  # lora: 200 is 2e-4
    lora_rank: int = Field(default=8, ge=1, le=256)  # lora; alpha is twice the rank
    min_steps: int = Field(default=500, ge=1, le=20_000)  # encoder_finetune
    warmup_percent: int = Field(default=10, ge=0, le=50)  # encoder_finetune: rising share of steps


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
