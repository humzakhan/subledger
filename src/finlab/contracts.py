"""Versioned boundaries: actual PDF evidence, drafts, reviews, and releases.

All financial lexemes and normalized values are strings. Evidence references
belong to the immutable artifact produced from the actual PDF, never to truth.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

CONTRACT_VERSION = "1"
FieldStatus = Literal["resolved", "absent", "ambiguous", "unreadable", "unsupported"]
DocumentStatus = Literal["complete", "partial", "failed", "needs_ocr"]
RecordState = Literal["draft", "fixture_reference", "reviewed"]
PermissionState = Literal["permitted", "unknown", "denied"]
SourceKind = Literal["private", "public", "fictional", "synthetic"]
Split = Literal["train", "dev", "test"]
BBox = tuple[float, float, float, float]


class ContractModel(BaseModel):
    """Unknown keys fail at input boundaries; attributes cannot be reassigned."""
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)


class ArtifactRef(ContractModel):
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    size_bytes: int = Field(ge=0)
    media_type: str

    @property
    def artifact_id(self) -> str:
        return self.sha256


class EvidenceRef(ContractModel):
    artifact_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    page_index: int = Field(ge=0)
    token_ids: list[str] = Field(default_factory=list)
    bbox: BBox | None = None
    field_path: str | None = None


class FieldValue(ContractModel):
    """Printed lexeme, optional normalized string, and explicit uncertainty."""
    raw: str | None = None
    value: str | None = None
    status: FieldStatus = "absent"
    evidence: list[EvidenceRef] = Field(default_factory=list)
    rule_version: str | None = None
    reason: str | None = None


class EvidenceWord(ContractModel):
    word_id: str
    line_id: str
    text: str
    bbox: BBox
    order: int = Field(ge=0)
    origin: Literal["native", "ocr"] = "native"


class EvidenceLine(ContractModel):
    line_id: str
    word_ids: list[str]
    text: str
    bbox: BBox


class EvidenceCell(ContractModel):
    cell_id: str
    table_id: str
    row: int = Field(ge=0)
    column: int = Field(ge=0)
    text: str | None = None
    bbox: BBox
    word_ids: list[str] = Field(default_factory=list)


class EvidencePage(ContractModel):
    page_index: int = Field(ge=0)
    width: float = Field(gt=0)
    height: float = Field(gt=0)
    rotation: int = 0
    classification: str
    coordinate_origin: Literal["top_left"] = "top_left"
    coordinate_units: Literal["points"] = "points"
    cropbox: BBox | None = None
    backend_mediabox: BBox | None = None
    backend_to_canonical_offset: tuple[float, float] | None = None
    words: list[EvidenceWord] = Field(default_factory=list)
    lines: list[EvidenceLine] = Field(default_factory=list)
    cells: list[EvidenceCell] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)


class EvidenceDocument(ContractModel):
    contract_version: Literal["evidence-v1"] = "evidence-v1"
    document_id: str
    original_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    backend: str
    backend_version: str
    backend_options: dict[str, str | int | bool] = Field(default_factory=dict)
    status: DocumentStatus
    pages: list[EvidencePage] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)


class Transaction(ContractModel):
    row_id: str
    account_id: str
    section_id: str
    transaction_date: FieldValue = Field(default_factory=FieldValue)
    posting_date: FieldValue = Field(default_factory=FieldValue)
    value_date: FieldValue = Field(default_factory=FieldValue)
    description: FieldValue = Field(default_factory=FieldValue)
    debit: FieldValue = Field(default_factory=FieldValue)
    credit: FieldValue = Field(default_factory=FieldValue)
    amount: FieldValue = Field(default_factory=FieldValue)
    signed_amount: FieldValue = Field(default_factory=FieldValue)
    posted_currency: FieldValue = Field(default_factory=FieldValue)
    original_amount: FieldValue = Field(default_factory=FieldValue)
    original_currency: FieldValue = Field(default_factory=FieldValue)
    running_balance: FieldValue = Field(default_factory=FieldValue)
    exchange_rate: FieldValue = Field(default_factory=FieldValue)
    fee: FieldValue = Field(default_factory=FieldValue)
    extensions: dict[str, FieldValue] = Field(default_factory=dict)
    sign_convention: str | None = None
    row_status: Literal["resolved", "partial", "ambiguous", "unsupported"] = "partial"
    issues: list[str] = Field(default_factory=list)


class AccountRecord(ContractModel):
    account_id: str
    section_id: str
    product: Literal["deposit", "credit_card", "unknown"] = "unknown"
    account_label: FieldValue = Field(default_factory=FieldValue)
    currency: FieldValue = Field(default_factory=FieldValue)
    opening_balance: FieldValue = Field(default_factory=FieldValue)
    closing_balance: FieldValue = Field(default_factory=FieldValue)
    rows: list[Transaction] = Field(default_factory=list)
    extensions: dict[str, FieldValue] = Field(default_factory=dict)
    reconciliation: Literal["pass", "fail", "not_applicable", "insufficient_evidence"] = (
        "insufficient_evidence"
    )
    issues: list[str] = Field(default_factory=list)


class StatementRecord(ContractModel):
    contract_version: Literal["statement-v1"] = "statement-v1"
    document_id: str
    original_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    evidence_artifact_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    state: RecordState = "draft"
    status: DocumentStatus = "partial"
    language: Literal["en", "fr", "unknown"] = "unknown"
    institution: FieldValue = Field(default_factory=FieldValue)
    period_start: FieldValue = Field(default_factory=FieldValue)
    period_end: FieldValue = Field(default_factory=FieldValue)
    accounts: list[AccountRecord] = Field(default_factory=list)
    extensions: dict[str, FieldValue] = Field(default_factory=dict)
    adapter: str = "generic-v1"
    ruleset_version: str = "1"
    issues: list[str] = Field(default_factory=list)


class PermissionRecord(ContractModel):
    contract_version: Literal["permission-v1"] = "permission-v1"
    permission_id: str
    access: PermissionState = "unknown"
    training: PermissionState = "unknown"
    redistribution: PermissionState = "unknown"
    evidence: list[str] = Field(default_factory=list)
    origin: SourceKind
    license: str | None = None
    supersedes: str | None = None


class SourceObservation(ContractModel):
    observation_id: str
    document_id: str
    source_id: str
    relative_path: str
    original_sha256: str
    acquired_at: str
    permission: PermissionRecord
    acquisition_event: str | None = None


class ReviewRevision(ContractModel):
    contract_version: Literal["review-v1"] = "review-v1"
    revision_id: str
    document_id: str
    original_sha256: str
    evidence_artifact_id: str
    record_artifact_id: str
    method: Literal["independent_review", "single_annotator_two_pass", "fixture_authored"]
    reviewer_id: str
    created_at: str
    rubric_version: str = "1"
    parent_revision_id: str | None = None
    issues: list[str] = Field(default_factory=list)


class SplitGroup(ContractModel):
    group_id: str
    split: Split
    document_ids: list[str] = Field(default_factory=list)
    family_ids: list[str] = Field(default_factory=list)
    parent_ids: list[str] = Field(default_factory=list)


class FrozenSplitManifest(ContractModel):
    contract_version: Literal["splits-v1"] = "splits-v1"
    manifest_id: str
    created_at: str
    groups: list[SplitGroup]
    spec_sha256: str
    source_fingerprint: str


class StageResult(ContractModel):
    stage_key: str
    stage: str
    status: Literal["succeeded", "partial", "failed", "blocked", "interrupted"]
    artifacts: dict[str, ArtifactRef] = Field(default_factory=dict)
    issues: list[str] = Field(default_factory=list)
    cached: bool = False
