"""Published synthetic manifests. Each is its own immutable artifact (separate from
the truth, the original PDF, and the evidence) and none carries human approval
except `TemplateApproval`, which only `service.approve_template` can create.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field

from finlab.contracts import ContractModel, Split
from finlab.synth.spec import Currency, Language, Product

_SHA = r"^[0-9a-f]{64}$"


class CaseTrace(ContractModel):
    case_id: str
    family_id: str
    parent_id: str
    group_id: str
    split: Split
    product: Product
    language: Language
    currency: Currency
    seed: int
    truth_artifact_id: str = Field(pattern=_SHA)
    original_sha256: str = Field(pattern=_SHA)
    document_id: str


class RenderManifest(ContractModel):
    """What produced the PDFs: spec, templates, assets, renderer, permission basis."""
    contract_version: Literal["synth-render-manifest-v1"] = "synth-render-manifest-v1"
    generator_version: str
    spec_sha256: str = Field(pattern=_SHA)
    split_manifest_id: str
    source_id: str
    template_version: str
    template_files: dict[str, str]
    template_set_sha256: str = Field(pattern=_SHA)
    asset_set_sha256: str = Field(pattern=_SHA)
    assets: list[dict[str, Any]]
    renderer: dict[str, str]
    permission_basis: dict[str, Any]
    cases: list[CaseTrace]
    family_layouts: dict[str, str] = Field(default_factory=dict)
    family_options: dict[str, dict[str, str | bool]] = Field(default_factory=dict)
    variant_provenance: dict[str, str | int] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)


class AlignmentManifest(ContractModel):
    """Provenance of one fixture-reference record; never human-approved."""
    contract_version: Literal["synth-alignment-v1"] = "synth-alignment-v1"
    case_id: str
    family_id: str
    parent_id: str
    group_id: str
    split: Split
    document_id: str
    original_sha256: str = Field(pattern=_SHA)
    truth_artifact_id: str = Field(pattern=_SHA)
    render_manifest_id: str = Field(pattern=_SHA)
    evidence_artifact_id: str = Field(pattern=_SHA)
    draft_artifact_id: str | None = None
    record_artifact_id: str = Field(pattern=_SHA)
    record_state: Literal["fixture_reference"] = "fixture_reference"
    record_status: Literal["complete", "partial", "failed", "needs_ocr"]
    human_approved: Literal[False] = False
    method: Literal["synthetic_alignment"] = "synthetic_alignment"
    rule_version: str
    currency_snapshot_artifact_id: str = Field(pattern=_SHA)
    normalization_ruleset: str
    summary: dict[str, Any]


class CaseResult(ContractModel):
    case_id: str
    family_id: str
    parent_id: str
    group_id: str
    split: Split
    product: Product
    language: Language
    currency: Currency
    status: Literal["aligned", "partial", "intake_failed", "alignment_failed"]
    document_id: str
    original_sha256: str
    truth_artifact_id: str
    render_manifest_id: str
    evidence_artifact_id: str | None = None
    draft_artifact_id: str | None = None
    alignment_manifest_id: str | None = None
    alignment_record_id: str | None = None
    source_copy: str | None = None  # file name inside the configured fictional source
    alignment: dict[str, Any] = Field(default_factory=dict)
    issues: list[str] = Field(default_factory=list)


class SyntheticRun(ContractModel):
    contract_version: Literal["synth-run-v1"] = "synth-run-v1"
    spec_sha256: str
    split_manifest_id: str
    render_manifest_id: str
    template_set_sha256: str
    asset_set_sha256: str
    template_approval: Literal["not_recorded"] = "not_recorded"
    cases: list[CaseResult]

    @property
    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for case in self.cases:
            out[case.status] = out.get(case.status, 0) + 1
        return out


class RepresentativePage(ContractModel):
    case_id: str
    original_sha256: str = Field(pattern=_SHA)
    pages: list[int] = Field(min_length=1, max_length=20)  # 1-based page numbers


class TemplateApproval(ContractModel):
    """A human reviewer's record for one exact template+asset version."""
    contract_version: Literal["synth-template-approval-v1"] = "synth-template-approval-v1"
    render_manifest_id: str = Field(pattern=_SHA)
    template_set_sha256: str = Field(pattern=_SHA)
    asset_set_sha256: str = Field(pattern=_SHA)
    reviewer_id: str
    method: Literal["independent_review", "single_annotator_two_pass"]
    reviewed_at: str
    representative: list[RepresentativePage]
    visible_fields_checked: bool
    rows_checked: bool
    findings: list[str] = Field(default_factory=list)
    unresolved_findings: list[str] = Field(default_factory=list)
    state: Literal["approved", "findings_open"]
