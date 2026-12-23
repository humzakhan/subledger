"""The registry entry type (SPEC-010 section 1.1)."""

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt

from subledger.shapes.enums import Shape

__all__ = ["ModelEntry", "ModelKind", "Quant"]

Quant = Literal["fp32", "fp16", "q8", "q4"]

_Sha256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class ModelKind(StrEnum):
    RULES = "rules"
    CLASSICAL = "classical"
    EMBEDDING = "embedding"
    ENCODER = "encoder"
    RERANKER = "reranker"
    GENERATIVE = "generative"
    OCR = "ocr"


class ModelEntry(BaseModel):
    """One model of the registry. `validate_entry` checks the rules between the fields."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9.-]{1,62}$")
    family: str
    kind: ModelKind
    shapes: list[Shape]
    source: str  # "builtin", "hf:<org>/<repo>" or "unverified"
    revision: str | None
    file_sha256: dict[str, _Sha256] = {}  # file path at `revision`; `model fetch` checks each
    params_total: StrictInt | None  # total, not active, for a mixture of experts
    params_active: StrictInt | None
    licence: str  # SPDX id, "LicenseRef-<name>" or "unverified"
    licence_url: str | None
    memory_mb: dict[Quant, StrictInt]
    verified: StrictBool
    verified_on: str | None  # YYYY-MM-DD
    notes: str = ""
