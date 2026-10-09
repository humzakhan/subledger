"""Content-free layout proposals and explicit local operator receipts."""

from typing import Literal

from pydantic import Field

from finlab.contracts import BBox, ContractModel

Digest = str
OpaqueID = str
TemplateLayout = Literal["ledger", "banded", "compact"]


class TableGeometry(ContractModel):
    bbox: BBox
    row_count: int = Field(ge=0)
    column_count: int = Field(ge=0)
    cell_count: int = Field(ge=0)
    column_bands: list[tuple[float, float]]


class PageGeometry(ContractModel):
    page_index: int = Field(ge=0)
    width: float = Field(gt=0)
    height: float = Field(gt=0)
    rotation: int
    cropbox: BBox | None
    content_bbox: BBox | None
    word_count: int = Field(ge=0)
    line_count: int = Field(ge=0)
    ocr_token_count: int = Field(ge=0)
    # Fixed-width spatial occupancy, without text or financial semantics.
    horizontal_occupancy: list[int]
    tables: list[TableGeometry]


class FormatProfile(ContractModel):
    contract_version: Literal["format-profile-v1"] = "format-profile-v1"
    state: Literal["proposed"] = "proposed"
    document_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    original_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    evidence_artifact_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    backend: Literal["pdfplumber", "docling"]
    backend_version: str = Field(max_length=80)
    evidence_status: Literal["complete", "partial", "needs_ocr"]
    permission_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    geometry_version: Literal["top-left-points-v1"] = "top-left-points-v1"
    pages: list[PageGeometry]


class FormatApproval(ContractModel):
    contract_version: Literal["format-approval-v1"] = "format-approval-v1"
    profile_artifact_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    document_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    original_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    permission_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    reviewer_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
    template_layout: TemplateLayout
    template_family_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
    group_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
    visible_layout_checked: Literal[True]
    permission_checked: Literal[True]
    # This mapping authorizes a trusted layout choice; it is not gold review,
    # permission to publish, or evidence of arbitrary bank coverage.
    scope: Literal["trusted-layout-mapping"] = "trusted-layout-mapping"
