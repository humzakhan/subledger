"""Single-writer local profile registration; no PDF decoding or template code."""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from finlab.contracts import ArtifactRef, BBox, EvidenceDocument, EvidencePage
from finlab.errors import FinlabError
from finlab.formats.models import FormatApproval, FormatProfile, PageGeometry, TableGeometry, TemplateLayout
from finlab.store import StoreSession
from finlab.util import canonical_json, identity

PROFILES = "format-profiles"
APPROVALS = "format-approvals"
Model = TypeVar("Model", bound=BaseModel)


def _read(session: StoreSession, artifact_id: str, model: type[Model]) -> Model:
    try:
        return model.model_validate(session.read_json(artifact_id))
    except ValidationError:
        raise FinlabError("invalid_format_artifact", "Format artifact violates its contract.", exit_code=2) from None


def _permission_fingerprint(session: StoreSession, document_id: str) -> str:
    if session.effective_permission(document_id, "access") != "permitted":
        raise FinlabError("permission_denied", "Reference document access is not permitted.", exit_code=6)
    # Hash local provenance; never copy source paths, permission prose or labels.
    return identity(sorted(identity(obs.model_dump(mode="json"))
                           for obs in session.observations(document_id)))


def _union(boxes: list[BBox]) -> BBox | None:
    if not boxes:
        return None
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


def _geometry(page: EvidencePage) -> PageGeometry:
    boxes = [w.bbox for w in page.words] + [c.bbox for c in page.cells]
    if any(not all(math.isfinite(x) for x in b)
           or not (0 <= b[0] <= b[2] <= page.width and 0 <= b[1] <= b[3] <= page.height)
           for b in boxes):
        raise FinlabError("invalid_geometry", "Reference evidence geometry is invalid.")
    occupancy = [0] * 32
    for word in page.words:
        column = min(31, int((word.bbox[0] + word.bbox[2]) / 2 / page.width * 32))
        occupancy[column] += 1
    grouped: dict[str, list] = defaultdict(list)
    for cell in page.cells:
        grouped[cell.table_id].append(cell)
    tables = []
    for table_id in sorted(grouped):
        cells = grouped[table_id]
        columns: dict[int, list[BBox]] = defaultdict(list)
        for cell in cells:
            columns[cell.column].append(cell.bbox)
        bbox = _union([c.bbox for c in cells])
        assert bbox is not None
        tables.append(TableGeometry(bbox=bbox, row_count=max(c.row for c in cells) + 1,
            column_count=max(c.column for c in cells) + 1, cell_count=len(cells),
            column_bands=[(min(b[0] for b in columns[c]), max(b[2] for b in columns[c]))
                          for c in sorted(columns)]))
    return PageGeometry(page_index=page.page_index, width=page.width, height=page.height,
        rotation=page.rotation, cropbox=page.cropbox, content_bbox=_union(boxes),
        word_count=len(page.words), line_count=len(page.lines),
        ocr_token_count=sum(w.origin == "ocr" for w in page.words),
        horizontal_occupancy=occupancy, tables=tables)


def _evidence(session: StoreSession, document_id: str, artifact_id: str) -> EvidenceDocument:
    document = session.document(document_id)
    registered = any(stage.status in {"succeeded", "partial"}
        and stage.artifacts.get("evidence") is not None
        and stage.artifacts["evidence"].sha256 == artifact_id for stage in session.stages(document_id))
    if not registered:
        raise FinlabError("unregistered_evidence", "Reference evidence is not a completed registered stage.")
    evidence = _read(session, artifact_id, EvidenceDocument)
    session.verify_object(document["original_sha256"])
    if (evidence.document_id != document_id or evidence.original_sha256 != document["original_sha256"]
            or evidence.backend not in {"pdfplumber", "docling"}
            or evidence.status == "failed" or not evidence.pages):
        raise FinlabError("evidence_mismatch", "Reference evidence does not match the document.")
    limits = session.config.limits
    if (len(evidence.pages) > limits.max_pages
            or len({p.page_index for p in evidence.pages}) != len(evidence.pages)
            or any(len(p.words) > limits.max_words_per_page or len(p.cells) > limits.max_cells_per_page
                   for p in evidence.pages)):
        raise FinlabError("evidence_limit", "Reference evidence exceeds layout bounds.")
    return evidence


def _profile(session: StoreSession, profile_id: str) -> FormatProfile:
    profile = _read(session, profile_id, FormatProfile)
    ref = session.get_named(PROFILES, profile.document_id)
    if ref is None or ref.sha256 != profile_id:
        raise FinlabError("unregistered_profile", "Format proposal is not registered.")
    if _permission_fingerprint(session, profile.document_id) != profile.permission_fingerprint:
        raise FinlabError("permission_changed", "Reference permissions changed; review must be renewed.", exit_code=6)
    evidence = _evidence(session, profile.document_id, profile.evidence_artifact_id)
    if evidence.original_sha256 != profile.original_sha256:
        raise FinlabError("profile_subject_mismatch", "Format proposal subject differs.")
    return profile


def propose_profile(session: StoreSession, document_id: str) -> ArtifactRef:
    """Propose geometry from immutable stage evidence, never from truth or OCR prose.

    Multiple evidence revisions require an explicit local selection in the
    `format-evidence` namespace. The selected object must still belong to a
    completed document stage. Previously registered proposals remain immutable.
    """
    session.guard(write=True)
    fingerprint = _permission_fingerprint(session, document_id)
    existing = session.get_named(PROFILES, document_id)
    if existing is not None:
        _profile(session, existing.sha256)
        return existing
    selected = session.get_named("format-evidence", document_id)
    candidates = {stage.artifacts["evidence"].sha256 for stage in session.stages(document_id)
        if stage.status in {"succeeded", "partial"} and "evidence" in stage.artifacts}
    if selected is not None:
        evidence_id = selected.sha256
    elif len(candidates) == 1:
        evidence_id = next(iter(candidates))
    else:
        raise FinlabError("reference_evidence_required", "Select one registered reference evidence artifact.", exit_code=2)
    evidence = _evidence(session, document_id, evidence_id)
    profile = FormatProfile(document_id=document_id, original_sha256=evidence.original_sha256,
        evidence_artifact_id=evidence_id, backend=evidence.backend, backend_version=evidence.backend_version,
        evidence_status=evidence.status, permission_fingerprint=fingerprint,
        pages=[_geometry(page) for page in evidence.pages])
    ref = session.publish_bytes(canonical_json(profile), "application/json")
    session.put_named(PROFILES, document_id, ref)
    return ref


def approve_profile(session: StoreSession, profile_artifact_id: str, *, reviewer_id: str,
                    template_layout: TemplateLayout, group_id: str,
                    visible_layout_checked: bool, permission_checked: bool,
                    template_family_id: str | None = None) -> ArtifactRef:
    """Record an operator's visible review; workers never infer these assertions."""
    session.guard(write=True)
    if visible_layout_checked is not True or permission_checked is not True:
        raise FinlabError("format_review_required", "Visible layout and permission review are required.", exit_code=6)
    profile = _profile(session, profile_artifact_id)
    try:
        approval = FormatApproval(profile_artifact_id=profile_artifact_id, document_id=profile.document_id,
            original_sha256=profile.original_sha256, permission_fingerprint=profile.permission_fingerprint,
            reviewer_id=reviewer_id, template_layout=template_layout, group_id=group_id,
            template_family_id=template_family_id or profile_artifact_id,
            visible_layout_checked=True, permission_checked=True)
    except ValidationError:
        raise FinlabError("invalid_format_review", "Format review needs bounded opaque identifiers and a trusted layout.", exit_code=2) from None
    # Immutable document/family linkage prevents later recipes from moving a
    # correlated reference to another group or remapping its reviewed template.
    linkage = session.publish_bytes(canonical_json({"contract_version": "format-link-v1",
        "template_family_id": approval.template_family_id, "template_layout": approval.template_layout,
        "group_id": approval.group_id}), "application/json")
    session.put_named("format-family-links", approval.template_family_id, linkage)
    session.put_named("format-document-links", profile.document_id, linkage)
    ref = session.publish_bytes(canonical_json(approval), "application/json")
    session.put_named(APPROVALS, ref.sha256, ref)
    session.put_named("format-profile-approvals", profile_artifact_id, ref)
    return ref


def validate_approval(session: StoreSession, approval_artifact_id: str, *, document_id: str,
                      profile_artifact_id: str, template_layout: TemplateLayout | None = None,
                      template_family_id: str | None = None, group_id: str | None = None) -> FormatApproval:
    """Check a selected registered receipt and all caller-specified subjects."""
    registered = session.get_named(APPROVALS, approval_artifact_id)
    selected = session.get_named("format-profile-approvals", profile_artifact_id)
    if (registered is None or registered.sha256 != approval_artifact_id
            or selected is None or selected.sha256 != approval_artifact_id):
        raise FinlabError("unregistered_format_approval", "Selected format review receipt is not registered.", exit_code=6)
    approval = _read(session, approval_artifact_id, FormatApproval)
    profile = _profile(session, profile_artifact_id)
    if (approval.document_id != document_id or profile.document_id != document_id
            or approval.profile_artifact_id != profile_artifact_id
            or approval.original_sha256 != profile.original_sha256
            or approval.permission_fingerprint != profile.permission_fingerprint
            or any(expected is not None and getattr(approval, key) != expected
                   for key, expected in (("template_layout", template_layout),
                       ("template_family_id", template_family_id), ("group_id", group_id)))):
        raise FinlabError("format_approval_subject_mismatch", "Selected format approval belongs to another subject.", exit_code=6)
    expected_link = identity({"contract_version": "format-link-v1",
        "template_family_id": approval.template_family_id, "template_layout": approval.template_layout,
        "group_id": approval.group_id})
    for namespace, name in (("format-family-links", approval.template_family_id),
                            ("format-document-links", document_id)):
        linkage = session.get_named(namespace, name)
        if linkage is None or linkage.sha256 != expected_link:
            raise FinlabError("format_group_mismatch", "Registered format grouping differs from the review.", exit_code=6)
    return approval


def register_format(session: StoreSession, payload: dict[str, Any]) -> dict[str, str]:
    """Temporal-safe handler: creates a proposal, or checks an existing receipt."""
    if set(payload) - {"document_id", "approval_artifact_sha256"} or not isinstance(payload.get("document_id"), str):
        raise FinlabError("invalid_format_command", "Format command requires an opaque document ID.", exit_code=2)
    document_id = payload["document_id"]
    ref = propose_profile(session, document_id)
    result = {"document_id": document_id, "profile_artifact_sha256": ref.sha256, "status": "proposed"}
    approval_id = payload.get("approval_artifact_sha256")
    if approval_id is not None:
        if not isinstance(approval_id, str):
            raise FinlabError("invalid_format_command", "Format command requires an approval artifact digest.", exit_code=2)
        approval = validate_approval(session, approval_id, document_id=document_id, profile_artifact_id=ref.sha256)
        result.update(status="approved", approval_artifact_sha256=approval_id,
            template_layout=approval.template_layout, template_family_id=approval.template_family_id,
            group_id=approval.group_id)
    return result
