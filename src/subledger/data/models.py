"""Requests and results of the data operations (SPEC-006 sections 1.2, 1.3 and 1.7)."""

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from subledger.storage.records import Provenance

__all__ = [
    "CarveRequest",
    "ImportMapping",
    "ImportRequest",
    "ImportResult",
    "MaterializedSets",
    "MoneySource",
    "Selection",
]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class MoneySource(_Model):
    """Where a Money property comes from. Exactly one of the two currency fields is set."""

    amount_column: str
    currency_column: str | None = None
    currency_const: str | None = None
    decimal: Literal[".", ","] = "."


class ImportMapping(_Model):
    """Input and label properties mapped to source columns."""

    inputs: dict[str, str | MoneySource]
    labels: dict[str, str]


class ImportRequest(_Model):
    task: str
    file: Path
    provenance: Provenance
    mapping: ImportMapping | None = None
    strict: bool = False


class CarveRequest(ImportRequest):
    """The first file of a task. With `resume`, `file` is ignored."""

    resume: bool = False
    content: bytes | None = None  # the bytes of `file`, when the caller has opened it


class ImportResult(_Model):
    ds_id: str
    already_imported: bool
    n_source_rows: int
    n_accepted: int
    n_train: int
    n_dev: int
    n_holdout: int | None
    n_excluded: int = 0
    n_quarantined: int
    n_duplicates_dropped: int = 0  # exact duplicates within the file (REQ-006-06)
    quarantine_by_reason: dict[str, int]
    holdout_locked: bool
    tier: Literal["T0", "T1"]
    n_missing_labels: int


@dataclass(frozen=True, slots=True)
class Selection:
    """The visible rows chosen by `select_rows`. IDs are sorted."""

    dataset_ids: tuple[str, ...]
    train_ids: tuple[str, ...]
    dev_ids: tuple[str, ...]
    n_conflicts_dropped: int
    rows_sha256: tuple[tuple[str, str], ...]
    dataset_hash: str


class MaterializedSets(_Model):
    train_path: Path
    dev_path: Path
    n_train: int
    n_dev: int
    dataset_ids: list[str]
    dataset_hash: str
    train_sha256: str
    dev_sha256: str
    n_conflicts_dropped: int
