"""The `JobSpec.params` of the torch backends, checked by the backend and by the worker.

`pair_reranker` has its own keys (SPEC-009 1.6). The other methods are Classify methods."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from subledger.backends.base import JobSpec
from subledger.backends.pairs import PAIR_LABELS
from subledger.core import ErrorCode, SubledgerError

__all__ = [
    "PAIR_METHOD",
    "EmbeddingParams",
    "PairParams",
    "Params",
    "Settings",
    "TrainingParams",
    "load_settings",
]

PAIR_METHOD: Final = "pair_reranker"

_LABELS = TypeAdapter(list[str])


class TrainingParams(BaseModel):
    """The keys every torch method takes. No floats: the learning rate is in millionths."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    text_fields: str = Field(min_length=1)
    label_field: str = Field(min_length=1)
    labels_json: str
    max_accepted_error: str
    max_length: int = Field(default=256, ge=16, le=4096)  # tokens per row, or per text of a pair
    batch_size: int = Field(default=8, ge=1, le=256)
    epochs: int = Field(default=3, ge=1, le=100)  # lora, encoder_finetune and pair_reranker
    learning_rate_micro: int = Field(default=200, ge=1, le=100_000)  # 200 is 2e-4
    lora_rank: int = Field(default=8, ge=1, le=256)  # alpha is twice the rank


class Params(TrainingParams):
    """The task keys of SPEC-009 1.4 plus the training keys. The regularisation is in
    thousandths."""

    payee_field: str = Field(min_length=1)  # part of every Classify job; not used here
    c_milli: int = Field(default=10_000, ge=1)  # embedding_head: C = c_milli / 1000
    max_iter: int = Field(default=200, ge=1)  # embedding_head
    head: Literal["logreg", "neighbours"] = "logreg"  # embedding_head
    neighbours_k: int = Field(default=5, ge=1, le=50)  # embedding_head, head=neighbours
    min_steps: int = Field(default=500, ge=1, le=20_000)  # encoder_finetune
    warmup_percent: int = Field(default=10, ge=0, le=50)  # encoder_finetune: rising share of steps


class PairParams(TrainingParams):
    """The keys of SPEC-009 1.6. The pipeline author writes `instruction`, never a row."""

    text_fields: str = Field(pattern="^query,document$")
    label_field: str = Field(pattern="^match$")
    instruction: str = Field(min_length=1, max_length=2000)


class EmbeddingParams(Params):
    """Explicit benchmark settings, with float32 as the historical default."""

    encoder_dtype: Literal["float32", "float16"] = "float32"
    encoder_revision: str | None = Field(default=None, pattern=r"^[0-9a-f]{40}$")


@dataclass(frozen=True, slots=True)
class Settings:
    params: TrainingParams
    text_fields: list[str]
    labels: list[str]

    def classify_params(self) -> Params:
        if not isinstance(self.params, Params):
            raise _invalid()
        return self.params

    def pair_params(self) -> PairParams:
        if not isinstance(self.params, PairParams):
            raise _invalid()
        return self.params

    def embedding_params(self) -> EmbeddingParams:
        if not isinstance(self.params, EmbeddingParams):
            raise _invalid()
        return self.params


def _invalid() -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, "Job params are not valid.")


def load_settings(job: JobSpec) -> Settings:
    """Raise `E_VALIDATION` when the params of `job` are not valid."""
    pair = job.method == PAIR_METHOD
    schema = {"embedding_head": EmbeddingParams, PAIR_METHOD: PairParams}.get(job.method, Params)
    try:
        params = schema.model_validate(job.params)
        labels = _LABELS.validate_json(params.labels_json)
        limit = Fraction(params.max_accepted_error)
    except (ValidationError, ValueError, ZeroDivisionError) as err:
        raise _invalid() from err
    if not labels or len(set(labels)) != len(labels) or not 0 <= limit <= 1:
        raise _invalid()
    if pair and labels != list(PAIR_LABELS):
        raise _invalid()
    if isinstance(params, EmbeddingParams):
        half = params.encoder_dtype == "float16"
        if (half and job.backend != "local-cuda") or (
            job.base_model == "qwen3-embedding-4b" and not half
        ):
            raise _invalid()
    return Settings(params, params.text_fields.split(","), labels)
