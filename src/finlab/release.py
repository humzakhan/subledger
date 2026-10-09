"""Immutable grouped splits and local, permission-gated evidence/label exports.

Publication means an immutable bundle inside the configured store, never upload.
Gold selection is explicit, including fixture provenance and review attestations.
"""
from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, TypeVar

from pydantic import Field, ValidationError

from finlab.contracts import (
    ArtifactRef, ContractModel, EvidenceDocument, EvidenceRef, FieldValue,
    FrozenSplitManifest, ReviewRevision, SplitGroup, StatementRecord,
)
from finlab.errors import FinlabError
from finlab.synth.records import AlignmentManifest, RenderManifest, TemplateApproval
from finlab.synth.spec import SynthSpec, spec_identity, synth_split_groups
from finlab.util import canonical_json, identity, load_json, source_fingerprint, utc_now

if TYPE_CHECKING:
    from finlab.store import StoreSession

ReleasePurpose = Literal["fixture_test", "private_benchmark", "training", "redistribution"]
ReleaseTask = Literal["visible_extraction", "normalization"]
SHA = r"^[0-9a-f]{64}$"
MAX_SELECTION_BYTES = 1_048_576
MAX_SELECTIONS = 1000
MAX_GROUPS = 1000
MAX_MEMBERS = 10_000
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
_MONEY = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$")
_Model = TypeVar("_Model", bound=ContractModel)


class ReleaseSelection(ContractModel):
    document_id: str = Field(min_length=1, max_length=80)
    evidence_artifact_id: str = Field(pattern=SHA)
    record_artifact_id: str = Field(pattern=SHA)
    review_revision_artifact_id: str | None = Field(default=None, pattern=SHA)
    alignment_manifest_artifact_id: str | None = Field(default=None, pattern=SHA)
    template_approval_artifact_id: str | None = Field(default=None, pattern=SHA)
    group_id: str = Field(min_length=1, max_length=80)


class ReleaseSelectionFile(ContractModel):
    selection_version: Literal["release-selection-v1"] = "release-selection-v1"
    selections: list[ReleaseSelection] = Field(min_length=1, max_length=MAX_SELECTIONS)


class CorrelationLink(ContractModel):
    """Operator-declared private correlation; no private account IDs are needed."""
    kind: Literal["original", "account", "source", "layout", "parent", "variant",
                  "near_duplicate", "period"]
    document_ids: list[str] = Field(min_length=2, max_length=MAX_MEMBERS)


class RealSplitSpec(ContractModel):
    freeze_version: Literal["grouped-real-v1"] = "grouped-real-v1"
    manifest_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
    groups: list[SplitGroup] = Field(min_length=1, max_length=MAX_GROUPS)
    correlation_links: list[CorrelationLink] = Field(default_factory=list, max_length=MAX_MEMBERS)
    grouping_complete: Literal[True]


class ReleaseResult(ContractModel):
    release_id: str
    manifest: ArtifactRef
    bundle_path: Path
    eligible_count: int
    excluded_count: int
    label: str


class ReviewClaims(ContractModel):
    critical_fields_checked: bool
    all_rows_checked: bool
    second_pass_completed: bool


class ReviewAttestation(ContractModel):
    contract_version: Literal["review-attestation-v1"] = "review-attestation-v1"
    revision_id: str
    revision_artifact_id: str = Field(pattern=SHA)
    candidate_id: str
    candidate_artifact_id: str = Field(pattern=SHA)
    packet_id: str
    annotator_id: str
    reviewer_id: str
    method: Literal["independent_review", "single_annotator_two_pass"]
    claims: ReviewClaims
    claim_source: Literal["operator_declared"]
    tool_verified_human_attention: Literal[False]
    unresolved_field_count: int = Field(ge=0)
    created_at: str


class ReviewCandidate(ContractModel):
    contract_version: Literal["review-candidate-v1"] = "review-candidate-v1"
    candidate_id: str
    packet_id: str
    packet_artifact_id: str = Field(pattern=SHA)
    document_id: str
    original_sha256: str = Field(pattern=SHA)
    evidence_artifact_id: str = Field(pattern=SHA)
    record_artifact_id: str = Field(pattern=SHA)
    fields_sha256: str = Field(pattern=SHA)
    rows_sha256: str = Field(pattern=SHA)
    binder_version: str
    normalization_ruleset: str
    currency_snapshot_artifact_id: str = Field(pattern=SHA)
    rubric_version: str
    report: dict[str, Any]


def _fail(code: str, message: str) -> None:
    raise FinlabError(code, message, exit_code=6)


def _identifier(value: str) -> None:
    if not _ID.fullmatch(value):
        _fail("invalid_selection", "An identifier is invalid.")


def _validate(model: type[_Model], value: Any) -> _Model:
    try:
        return model.model_validate(value)
    except (ValidationError, ValueError, TypeError):
        raise FinlabError("invalid_selection", "Artifact schema is invalid.", exit_code=6) from None


def _load_model(session: StoreSession, sha: str, model: type[_Model]) -> _Model:
    if not re.fullmatch(SHA, sha):
        _fail("invalid_selection", "An artifact hash is invalid.")
    return _validate(model, session.read_json(sha))


def load_release_selections(path: Path) -> list[ReleaseSelection]:
    """Strict, duplicate-key rejecting, bounded operator selection file."""
    return _validate(ReleaseSelectionFile, load_json(path, max_bytes=MAX_SELECTION_BYTES)).selections


def load_real_split_spec(path: Path) -> RealSplitSpec:
    return _validate(RealSplitSpec, load_json(path, max_bytes=MAX_SELECTION_BYTES))


def _group_map(groups: list[SplitGroup]) -> dict[str, SplitGroup]:
    if not groups or len(groups) > MAX_GROUPS:
        _fail("split_conflict", "Split groups are empty or exceed the bound.")
    result: dict[str, SplitGroup] = {}
    seen: dict[str, set[str]] = {key: set() for key in ("document_ids", "family_ids", "parent_ids")}
    members = 0
    for group in groups:
        _identifier(group.group_id)
        if group.group_id in result:
            _fail("split_conflict", "Duplicate split group.")
        if not (group.document_ids or group.family_ids or group.parent_ids):
            _fail("split_conflict", "A split group has no members.")
        result[group.group_id] = group
        for key, identifiers in seen.items():
            values = getattr(group, key)
            members += len(values)
            for value in values:
                _identifier(value)
                if value in identifiers:
                    _fail("split_conflict", "Duplicate or overlapping split member.")
                identifiers.add(value)
    if members > MAX_MEMBERS:
        _fail("split_conflict", "Split membership exceeds the bound.")
    return result


def freeze_splits(
    session: StoreSession, *, manifest_id: str, groups: list[SplitGroup], spec_sha256: str,
    correlation_links: list[CorrelationLink] | None = None, grouping_complete: bool = False,
) -> ArtifactRef:
    """Freeze assignments without rebalancing; real grouping needs attestation.

    Same originals and declared account/source/layout/parent/variant correlations
    stay in one group. Synthetic family/parent membership predates augmentation.
    """
    _identifier(manifest_id)
    if not re.fullmatch(SHA, spec_sha256):
        _fail("invalid_selection", "The split spec hash is invalid.")
    groups = [_validate(SplitGroup, group) for group in groups]
    _group_map(groups)
    links = [_validate(CorrelationLink, link) for link in (correlation_links or [])]
    if len(links) > MAX_MEMBERS:
        _fail("split_conflict", "Correlation declarations exceed the bound.")
    doc_groups = {doc: g.group_id for g in groups for doc in g.document_ids}
    if doc_groups and not grouping_complete:
        _fail("grouping_unresolved", "Real correlation grouping must be explicitly complete.")
    originals: dict[str, str] = {}
    for doc, group_id in doc_groups.items():
        original = session.document(doc)["original_sha256"]
        if original in originals and originals[original] != group_id:
            _fail("split_conflict", "Correlated originals cross split groups.")
        originals[original] = group_id
    for link in links:
        if len(set(link.document_ids)) != len(link.document_ids):
            _fail("split_conflict", "Duplicate correlation member.")
        if any(doc not in doc_groups for doc in link.document_ids):
            _fail("split_conflict", "A correlation member is not in the split.")
        if len({doc_groups[doc] for doc in link.document_ids}) != 1:
            _fail("split_conflict", "Declared correlations cross split groups.")
    grouping = {"grouping_version": "grouping-v1", "manifest_id": manifest_id,
                "spec_sha256": spec_sha256, "grouping_complete": grouping_complete,
                "correlation_links": [link.model_dump(mode="json") for link in links],
                "original_groups": originals}
    existing = session.get_named("split_manifest", manifest_id)
    if existing is not None:
        frozen = _load_model(session, existing.sha256, FrozenSplitManifest)
        attested = session.get_named("split_grouping", manifest_id)
        if (frozen.groups != groups or frozen.spec_sha256 != spec_sha256 or attested is None
                or session.read_json(attested.sha256) != grouping):
            _fail("split_conflict", "An immutable split ID has different assignments or grouping.")
        return existing
    grouping_ref = session.publish_bytes(canonical_json(grouping), "application/json")
    session.put_named("split_grouping", manifest_id, grouping_ref)
    frozen = FrozenSplitManifest(manifest_id=manifest_id, created_at=utc_now(), groups=groups,
                                 spec_sha256=spec_sha256, source_fingerprint=source_fingerprint())
    ref = session.publish_bytes(canonical_json(frozen), "application/json")
    session.put_named("split_manifest", manifest_id, ref)
    return ref


def freeze_synthetic_splits(
    session: StoreSession, spec: SynthSpec, *, manifest_id: str | None = None,
) -> ArtifactRef:
    spec = _validate(SynthSpec, spec)
    sha = spec_identity(spec)
    return freeze_splits(session, manifest_id=manifest_id or sha,
                         groups=synth_split_groups(spec), spec_sha256=sha)


def _frozen(session: StoreSession, manifest_id: str) -> tuple[ArtifactRef, FrozenSplitManifest]:
    _identifier(manifest_id)
    ref = session.get_named("split_manifest", manifest_id)
    if ref is None:
        _fail("split_missing", "The selected frozen split manifest is absent.")
    assert ref is not None
    manifest = _load_model(session, ref.sha256, FrozenSplitManifest)
    if manifest.manifest_id != manifest_id:
        _fail("split_conflict", "The selected split manifest identity differs.")
    _group_map(manifest.groups)
    doc_groups = {doc: group.group_id for group in manifest.groups for doc in group.document_ids}
    if doc_groups:
        grouping_ref = session.get_named("split_grouping", manifest_id)
        if grouping_ref is None:
            _fail("grouping_unresolved", "Real-document grouping provenance is absent.")
        assert grouping_ref is not None
        grouping = session.read_json(grouping_ref.sha256)
        if (grouping.get("grouping_version") != "grouping-v1" or grouping.get("manifest_id") != manifest_id
                or grouping.get("spec_sha256") != manifest.spec_sha256 or grouping.get("grouping_complete") is not True):
            _fail("grouping_unresolved", "Real-document grouping provenance is incompatible.")
        originals: dict[str, str] = {}
        for doc, group_id in doc_groups.items():
            original = session.document(doc)["original_sha256"]
            if original in originals and originals[original] != group_id:
                _fail("split_conflict", "Correlated originals cross frozen groups.")
            originals[original] = group_id
        if grouping.get("original_groups") != originals:
            _fail("split_conflict", "Original identities differ from frozen grouping provenance.")
    return ref, manifest


def _permission_audit(session: StoreSession, document_id: str, purpose: ReleasePurpose) -> dict[str, Any]:
    observations = session.observations(document_id)
    if not observations:
        _fail("permission_blocked", "Document provenance is missing.")
    original = session.document(document_id)["original_sha256"]
    if any(o.document_id != document_id or o.original_sha256 != original for o in observations):
        _fail("integrity_failure", "Source observation identity differs.")
    effective = {action: session.effective_permission(document_id, action)
                 for action in ("access", "training", "redistribution")}
    required = ["access"]
    if purpose in ("training", "redistribution"):
        required.append("training")
    if purpose == "redistribution":
        required.append("redistribution")
    if any(effective[action] != "permitted" for action in required):
        _fail("permission_blocked", "The purpose requires explicit effective permission.")
    if purpose == "fixture_test" and any(
        o.permission.origin not in ("fictional", "synthetic") for o in observations
    ):
        _fail("fixture_origin_blocked", "Every fixture observation must be fictional or synthetic.")
    return {"effective": effective,
            "conflicts": [a for a in effective if len({getattr(o.permission, a) for o in observations}) > 1],
            "observations": [{"observation_id": o.observation_id, "source_id": o.source_id,
                              "permission": o.permission.model_dump(mode="json"),
                              "permission_sha256": identity(o.permission)} for o in observations],
            "origins": sorted({o.permission.origin for o in observations})}


def box_iou(left: tuple[float, float, float, float], right: tuple[float, float, float, float]) -> float:
    """Geometry alone uses floats; finances never do."""
    intersection = max(0.0, min(left[2], right[2]) - max(left[0], right[0])) * max(
        0.0, min(left[3], right[3]) - max(left[1], right[1]))
    a = max(0.0, left[2] - left[0]) * max(0.0, left[3] - left[1])
    b = max(0.0, right[2] - right[0]) * max(0.0, right[3] - right[1])
    union = a + b - intersection
    return intersection / union if union > 0 else 0.0


def whitespace(value: str) -> str:
    """Whitespace-only equivalence, retaining case and accents."""
    return " ".join(value.split())


def evidence_components(
    evidence: EvidenceDocument, artifact_id: str, refs: list[EvidenceRef],
) -> list[tuple[int, str, tuple[float, float, float, float]]] | None:
    """Resolve actual tokens into line components; boxes alone are unsupported."""
    components: list[tuple[int, str, tuple[float, float, float, float]]] = []
    pages = {p.page_index: p for p in evidence.pages}
    for ref in refs:
        page = pages.get(ref.page_index)
        if ref.artifact_id != artifact_id or page is None or not ref.token_ids:
            return None
        words = {w.word_id: w for w in page.words}
        cells = {c.cell_id: c for c in page.cells}
        selected = []
        cell_parts = []
        if len(set(ref.token_ids)) != len(ref.token_ids):
            return None
        for token in ref.token_ids:
            if token in words:
                selected.append(words[token])
            elif token in cells:
                cell = cells[token]
                if cell.text is None:
                    return None
                cell_parts.append((ref.page_index, cell.text, cell.bbox))
            else:
                return None
        if selected and cell_parts:
            return None
        lines: dict[str, list[Any]] = {}
        for word in sorted(selected, key=lambda w: w.order):
            lines.setdefault(word.line_id, []).append(word)
        parts = [(ref.page_index, " ".join(w.text for w in line),
                  (min(w.bbox[0] for w in line), min(w.bbox[1] for w in line),
                   max(w.bbox[2] for w in line), max(w.bbox[3] for w in line)))
                 for line in lines.values()] + cell_parts
        if not parts:
            return None
        if any(not (0 <= b[0] < b[2] <= page.width and 0 <= b[1] < b[3] <= page.height)
               for _, _, b in parts):
            return None
        if ref.bbox is not None:
            enclosing = (min(p[2][0] for p in parts), min(p[2][1] for p in parts),
                         max(p[2][2] for p in parts), max(p[2][3] for p in parts))
            if box_iou(ref.bbox, enclosing) < 0.80:
                return None
        for part in parts:
            if part not in components:
                components.append(part)
    return components or None


_SEMANTIC_ONLY_REASONS = frozenset({
    "date_lexeme_limit", "year_requires_statement_period", "ambiguous_or_invalid_date",
    "date_outside_statement_period", "unsupported_statement_period", "dollar_currency_unknown",
    "currency_outside_snapshot", "currency_effective_date_unresolved", "money_lexeme_limit",
    "conflicting_sign_markers", "unsupported_money_syntax", "ambiguous_three_digit_separator",
    "invalid_decimal_separator", "invalid_fraction", "mixed_grouping_marks",
    "invalid_digit_grouping", "invalid_integer", "invalid_decimal",
    "balance_or_fx_suffix_semantics_unknown", "balance_suffix_semantics_unknown",
    "balance_currency_unresolved", "printed_extra_field_semantics_unsupported",
})
_VISUAL_UNCERTAINTY_REASONS = frozenset({
    "conflicting_visible_values", "uncertain_column_assignment", "uncertain_row_boundary",
    "missing_token_evidence", "fixture_visible_field_unresolved", "unexpected visible text",
    "visible text is a fragment of the printed value", "visible text differs from the printed value",
    "several visible rows fit equally well", "label appears more than once",
})


def visible_field_is_printed(field: FieldValue) -> bool:
    """Printed availability is distinct from interpretation of dates/money/currency.

    Unknown/annotator-declared ambiguity remains visual uncertainty. Only known
    semantic abstentions can retain a copy target; no normalized value is inferred.
    """
    if field.raw is None or not field.raw.strip() or field.reason in _VISUAL_UNCERTAINTY_REASONS:
        return False
    return field.status == "resolved" or (
        field.status in ("ambiguous", "unsupported") and field.reason in _SEMANTIC_ONLY_REASONS
    )


def _raw_supported(field: FieldValue, evidence: EvidenceDocument, artifact_id: str) -> bool:
    if field.raw is None:
        return False
    parts = evidence_components(evidence, artifact_id, field.evidence)
    if parts is None:
        return False
    raw = whitespace(field.raw)
    # Date/currency rules retain additional period/account context references.
    # The printed raw lexeme must still be supported by contiguous actual text.
    texts = [whitespace(p[1]) for p in parts]
    for start in range(len(texts)):
        joined = ""
        for text in texts[start:]:
            joined = (joined + " " + text).strip()
            if joined == raw:
                return True
            if len(joined) > len(raw):
                break
    # Intake may retain a printed label and value inside one actual word token.
    # Preserve its real coarse box; never invent character-level geometry.
    from finlab.util import inline_value_spans
    if sum(len(inline_value_spans(text, field.raw)) for text in texts) == 1:
        return True
    if raw in ("CAD", "USD", "EUR", "JPY", "CAD$", "USD$", "CA$", "US$", "C$",
               "$CAD", "$USD", "$CA", "$US", "$", "€"):
        return any(re.search(r"(?<![A-Za-z])" + re.escape(raw) + r"(?![A-Za-z])", text)
                   is not None for text in texts)
    return False


def field_supported(field: FieldValue, evidence: EvidenceDocument, artifact_id: str) -> bool:
    return field.status == "resolved" and _raw_supported(field, evidence, artifact_id)


def visible_field_supported(field: FieldValue, evidence: EvidenceDocument, artifact_id: str) -> bool:
    """Require exact printed raw text and actual evidence, independently of semantics."""
    return visible_field_is_printed(field) and _raw_supported(field, evidence, artifact_id)


def normalized_field_supported(field: FieldValue, evidence: EvidenceDocument, artifact_id: str) -> bool:
    """A normalized dependency claim is distinct from a visible-copy claim."""
    if field.raw is not None:
        return field_supported(field, evidence, artifact_id)
    return (field.status == "resolved" and field.rule_version == "1"
            and field.reason in ("account_currency_context", "deposit_balance_change-v1",
                                 "card_liability_change-v1")
            and evidence_components(evidence, artifact_id, field.evidence) is not None)


def _evidence_structure(evidence: EvidenceDocument, session: StoreSession) -> None:
    limits = session.config.limits
    if not evidence.pages or len(evidence.pages) > limits.max_pages:
        _fail("input_ineligible", "Evidence pages are missing or exceed the bound.")
    if len({p.page_index for p in evidence.pages}) != len(evidence.pages):
        _fail("input_ineligible", "Evidence page identifiers are duplicated.")
    for page in evidence.pages:
        if len(page.words) > limits.max_words_per_page or len(page.cells) > limits.max_cells_per_page:
            _fail("input_ineligible", "Evidence components exceed configured bounds.")
        tokens = [w.word_id for w in page.words] + [c.cell_id for c in page.cells]
        if len(set(tokens)) != len(tokens):
            _fail("input_ineligible", "Evidence token identifiers are duplicated.")


def _record_fields(record: StatementRecord) -> list[FieldValue]:
    """All fields, including extension claims, must have real evidence if resolved."""
    result = [record.institution, record.period_start, record.period_end, *record.extensions.values()]
    for account in record.accounts:
        result.extend([account.account_label, account.currency, account.opening_balance,
                       account.closing_balance, *account.extensions.values()])
        for row in account.rows:
            result.extend(getattr(row, name) for name in type(row).model_fields
                          if isinstance(getattr(row, name), FieldValue))
            result.extend(row.extensions.values())
    return result


def _eligible(record: StatementRecord, evidence: EvidenceDocument, sha: str, task: ReleaseTask) -> None:
    if record.status in ("failed", "needs_ocr") or evidence.status != "complete" or not record.accounts:
        _fail("task_ineligible", "Usable complete evidence and account labels are required.")
    if len(record.accounts) > 256 or sum(len(a.rows) for a in record.accounts) > 20_000:
        _fail("task_ineligible", "Record accounts or rows exceed the release bound.")
    account_ids: set[str] = set()
    sections: set[str] = set()
    row_ids: set[str] = set()
    for account in record.accounts:
        if account.account_id in account_ids or account.section_id in sections:
            _fail("task_ineligible", "Account or section identifiers are duplicated.")
        account_ids.add(account.account_id)
        sections.add(account.section_id)
        if account.product not in ("deposit", "credit_card") or not account.rows:
            _fail("task_ineligible", "The task requires supported account semantics and rows.")
        anchor_support = visible_field_supported if task == "visible_extraction" else field_supported
        if not anchor_support(account.account_label, evidence, sha):
            _fail("task_ineligible", "Account attribution requires a visible anchor.")
        for row in account.rows:
            if row.row_id in row_ids or row.account_id != account.account_id or row.section_id != account.section_id:
                _fail("task_ineligible", "Row identity or account attribution is invalid.")
            row_ids.add(row.row_id)
            # Optional absent/ambiguous fields do not remove an otherwise eligible row.
            if row.row_status in ("ambiguous", "unsupported"):
                _fail("task_ineligible", "Unsupported or ambiguous rows are ineligible.")
            if task == "visible_extraction" and "fixture_visible_field_unresolved" in row.issues:
                _fail("task_ineligible", "Fixture visible matching has unresolved fields.")
            required = [row.transaction_date, row.description]
            if task == "normalization":
                required.extend([row.signed_amount, row.posted_currency])
                if not row.sign_convention or not row.signed_amount.rule_version:
                    _fail("task_ineligible", "Normalization requires explicit sign/rule semantics.")
            else:
                amounts = [f for f in (row.amount, row.debit, row.credit)
                           if visible_field_supported(f, evidence, sha)]
                if not amounts:
                    _fail("task_ineligible", "A visible amount column is required.")
                required.extend(amounts)
            support = normalized_field_supported if task == "normalization" else visible_field_supported
            if any(not support(f, evidence, sha) for f in required):
                _fail("task_ineligible", "Required labels lack resolved visible evidence.")
            if task == "normalization":
                for f in (row.transaction_date, row.signed_amount, row.posted_currency):
                    if f.value is None or f.rule_version is None:
                        _fail("task_ineligible", "Required normalized values and rules are missing.")
                try:
                    date.fromisoformat(row.transaction_date.value or "")
                    amount = row.signed_amount.value or ""
                    if len(amount) > 80 or not _MONEY.fullmatch(amount) or not Decimal(amount).is_finite():
                        raise ValueError("amount")
                    if not re.fullmatch(r"[A-Z]{3}", row.posted_currency.value or ""):
                        raise ValueError("currency")
                except (ValueError, InvalidOperation):
                    _fail("task_ineligible", "Normalized financial fields are invalid.")
    for f in _record_fields(record):
        if task == "normalization" and f.status == "resolved" and not normalized_field_supported(f, evidence, sha):
            _fail("task_ineligible", "A resolved label lacks actual visible support.")
        if task == "visible_extraction" and visible_field_is_printed(f) and not visible_field_supported(f, evidence, sha):
            _fail("task_ineligible", "A printed label lacks actual visible support.")


def _check_normalization(
    session: StoreSession, record: StatementRecord, provenance: dict[str, Any],
) -> dict[str, str]:
    """Recompute semantics from raw fields, never from synthetic truth."""
    from finlab.normalize import normalize_record

    snapshot_id = provenance.get("currency_snapshot_artifact_id")
    if not isinstance(snapshot_id, str) or not re.fullmatch(SHA, snapshot_id):
        _fail("task_ineligible", "Selected labels have no immutable currency snapshot.")
    snapshot = session.read_json(snapshot_id)
    if provenance.get("normalization_ruleset") != record.ruleset_version:
        _fail("task_ineligible", "Selected labels have incompatible normalization rules.")
    recomputed = normalize_record(record, currency_snapshot=snapshot)
    for selected, calculated in zip(_record_fields(record), _record_fields(recomputed)):
        if selected.status == "resolved" and (
            calculated.status != "resolved" or calculated.value != selected.value
            or calculated.rule_version != selected.rule_version
        ):
            _fail("task_ineligible", "Selected normalized labels differ from deterministic rules.")
    return {"currency_snapshot_artifact_id": snapshot_id, "normalization_ruleset": record.ruleset_version}


def _human_review(
    session: StoreSession, revision: ReviewRevision, revision_sha: str,
) -> dict[str, Any]:
    registered = session.get_named("review_revisions", revision.revision_id)
    if registered is None or registered.sha256 != revision_sha:
        _fail("review_required", "The exact selected revision is not registered as human-reviewed.")
    ref = session.get_named("review_attestations", revision.revision_id)
    if ref is None:
        _fail("review_required", "The selected revision has no human review attestation.")
    assert ref is not None
    attestation = _load_model(session, ref.sha256, ReviewAttestation)
    if (attestation.revision_id != revision.revision_id or attestation.revision_artifact_id != revision_sha
            or attestation.reviewer_id != revision.reviewer_id or attestation.method != revision.method
            or not attestation.annotator_id.strip() or not attestation.reviewer_id.strip()
            or not attestation.claims.critical_fields_checked or not attestation.claims.all_rows_checked):
        _fail("review_required", "The selected human review attestation is incompatible or incomplete.")
    if revision.method == "independent_review":
        if attestation.annotator_id == attestation.reviewer_id:
            _fail("review_required", "Independent review requires distinct people.")
    elif (attestation.annotator_id != attestation.reviewer_id
          or not attestation.claims.second_pass_completed):
        _fail("review_required", "Single-annotator review requires an explicit second pass.")
    candidate_ref = session.get_named("review_candidates", attestation.candidate_id)
    if candidate_ref is None or candidate_ref.sha256 != attestation.candidate_artifact_id:
        _fail("review_required", "The selected review candidate hash differs from the attestation.")
    candidate = _load_model(session, candidate_ref.sha256, ReviewCandidate)
    if (candidate.candidate_id != attestation.candidate_id or candidate.packet_id != attestation.packet_id
            or candidate.document_id != revision.document_id or candidate.original_sha256 != revision.original_sha256
            or candidate.evidence_artifact_id != revision.evidence_artifact_id):
        _fail("integrity_failure", "Review candidate identity differs from the selected revision.")
    candidate_record = _load_model(session, candidate.record_artifact_id, StatementRecord)
    if identity(candidate_record.model_copy(update={"state": "reviewed"})) != revision.record_artifact_id:
        _fail("integrity_failure", "Selected reviewed labels differ from the attested candidate.")
    return {"review_attestation_artifact_id": ref.sha256,
            "review_attestation": attestation.model_dump(mode="json"),
            "currency_snapshot_artifact_id": candidate.currency_snapshot_artifact_id,
            "normalization_ruleset": candidate.normalization_ruleset}


def selected_gold(
    session: StoreSession, selection: ReleaseSelection, frozen: FrozenSplitManifest,
    *, purpose: ReleasePurpose,
    global_template_approval: tuple[str, int, str, str | None] | None = None,
) -> tuple[StatementRecord, EvidenceDocument, dict[str, Any]]:
    """Check exact provenance; task completeness is a separate release gate."""
    selection = _validate(ReleaseSelection, selection)
    _identifier(selection.document_id)
    group = _group_map(frozen.groups).get(selection.group_id)
    if group is None:
        _fail("split_conflict", "The selected group is absent from the frozen split.")
    record = _load_model(session, selection.record_artifact_id, StatementRecord)
    evidence = _load_model(session, selection.evidence_artifact_id, EvidenceDocument)
    _evidence_structure(evidence, session)
    original = session.document(selection.document_id)["original_sha256"]
    if (record.document_id != selection.document_id or evidence.document_id != selection.document_id
            or record.original_sha256 != original or evidence.original_sha256 != original
            or record.evidence_artifact_id != selection.evidence_artifact_id):
        _fail("integrity_failure", "Selected record, evidence and original identities differ.")
    audit = _permission_audit(session, selection.document_id, purpose)
    session.read_bytes(original, max_bytes=session.config.limits.max_pdf_bytes)
    if (selection.review_revision_artifact_id is None) == (selection.alignment_manifest_artifact_id is None):
        _fail("review_required", "Select exactly one review revision or alignment manifest.")
    provenance: dict[str, Any] = {"selection": selection.model_dump(mode="json"),
                                 "original_sha256": original, "permissions": audit,
                                 "split": group.split, "group_id": group.group_id,
                                 "template_approval_artifact_id": selection.template_approval_artifact_id}
    alignment: AlignmentManifest | None = None
    if selection.alignment_manifest_artifact_id:
        alignment = _load_model(session, selection.alignment_manifest_artifact_id, AlignmentManifest)
        if purpose != "fixture_test" or record.state != "fixture_reference":
            _fail("review_required", "Synthetic alignment alone is fixture-only.")
        if (alignment.document_id != selection.document_id or alignment.original_sha256 != original
                or alignment.evidence_artifact_id != selection.evidence_artifact_id
                or alignment.record_artifact_id != selection.record_artifact_id):
            _fail("integrity_failure", "Selected alignment identities differ.")
        if (alignment.group_id != group.group_id or alignment.split != group.split
                or alignment.family_id not in group.family_ids or alignment.parent_id not in group.parent_ids):
            _fail("split_conflict", "Synthetic family or parent differs from the frozen group.")
        render = _load_model(session, alignment.render_manifest_id, RenderManifest)
        if render.split_manifest_id != frozen.manifest_id or render.spec_sha256 != frozen.spec_sha256:
            _fail("split_conflict", "Render provenance differs from the frozen spec.")
        cases = [c for c in render.cases if c.case_id == alignment.case_id]
        keys = ("document_id", "original_sha256", "truth_artifact_id", "family_id", "parent_id", "group_id", "split")
        if len(cases) != 1 or any(getattr(cases[0], key) != getattr(alignment, key) for key in keys):
            _fail("integrity_failure", "Selected render case differs from alignment.")
        session.read_bytes(alignment.truth_artifact_id, max_bytes=session.config.limits.max_worker_output_bytes)
        provenance.update({"method": alignment.method, "human_approved": False,
                           "alignment": alignment.model_dump(mode="json"),
                           "render_manifest_id": alignment.render_manifest_id,
                           "template_set_sha256": render.template_set_sha256,
                           "asset_set_sha256": render.asset_set_sha256})
        alignment_data = alignment.model_dump(mode="json")
        provenance.update({"currency_snapshot_artifact_id": alignment_data.get("currency_snapshot_artifact_id"),
                           "normalization_ruleset": alignment_data.get("normalization_ruleset")})
    else:
        assert selection.review_revision_artifact_id is not None
        revision = _load_model(session, selection.review_revision_artifact_id, ReviewRevision)
        if (revision.document_id != selection.document_id or revision.original_sha256 != original
                or revision.evidence_artifact_id != selection.evidence_artifact_id
                or revision.record_artifact_id != selection.record_artifact_id):
            _fail("integrity_failure", "Selected review identities differ.")
        fixture = revision.method == "fixture_authored"
        if (fixture and (purpose != "fixture_test" or record.state != "fixture_reference")) or (
            not fixture and record.state != "reviewed"
        ):
            _fail("review_required", "Record state and review purpose are incompatible.")
        open_findings = [issue for issue in revision.issues
                         if not re.fullmatch(r"unresolved_fields:\d+|record_status:partial", issue)]
        if not revision.reviewer_id.strip() or open_findings:
            _fail("review_required", "Selected review has unresolved findings or no reviewer.")
        provenance.update({"method": revision.method, "human_approved": not fixture,
                           "review": revision.model_dump(mode="json")})
        if not fixture:
            provenance.update(_human_review(session, revision, selection.review_revision_artifact_id))
    global_provenance = None
    if global_template_approval is not None:
        recipe_id, case_index, approval_sha, preset = global_template_approval
        global_provenance = verify_recipe_template_selection(
            session, recipe_id, case_index, approval_sha, selection, frozen, preset=preset)
        if provenance.get("currency_snapshot_artifact_id") != global_provenance["currency_snapshot_artifact_id"]:
            _fail("integrity_failure", "Selected labels differ from the frozen recipe currency snapshot.")
        provenance.update(global_provenance)
    synthetic = "synthetic" in audit["origins"]
    if alignment is None and selection.document_id not in group.document_ids:
        if not synthetic or (selection.template_approval_artifact_id is None and global_provenance is None):
            _fail("split_conflict", "The document is not assigned to this frozen group.")
    if (synthetic and alignment is None and selection.template_approval_artifact_id is None
            and global_provenance is None):
        _fail("template_review_required", "Human-reviewed synthetic labels need an exact template approval.")
    if selection.template_approval_artifact_id:
        approval = _load_model(session, selection.template_approval_artifact_id, TemplateApproval)
        approval_name = f"{approval.render_manifest_id[:24]}.{selection.template_approval_artifact_id[:16]}"
        registered = session.get_named("synth_template_approval", approval_name)
        if registered is None or registered.sha256 != selection.template_approval_artifact_id:
            _fail("template_review_required", "The exact selected template approval is not registered.")
        render = _load_model(session, approval.render_manifest_id, RenderManifest)
        if (approval.state != "approved" or approval.unresolved_findings or not approval.reviewer_id.strip()
                or not approval.visible_fields_checked or not approval.rows_checked or not approval.representative
                or approval.template_set_sha256 != render.template_set_sha256
                or approval.asset_set_sha256 != render.asset_set_sha256):
            _fail("template_review_required", "Template approval is incomplete or incompatible.")
        if alignment is not None and approval.render_manifest_id != alignment.render_manifest_id:
            _fail("template_review_required", "Template approval differs from the selected render.")
        if render.split_manifest_id != frozen.manifest_id or render.spec_sha256 != frozen.spec_sha256:
            _fail("split_conflict", "Template render uses a different frozen split.")
        cases = [c for c in render.cases if c.document_id == selection.document_id and c.original_sha256 == original]
        if len(cases) != 1 or cases[0].group_id != group.group_id or cases[0].split != group.split:
            _fail("split_conflict", "The reviewed synthetic case is not assigned to this group.")
        if cases[0].family_id not in group.family_ids or cases[0].parent_id not in group.parent_ids:
            _fail("split_conflict", "The reviewed family or parent is not in this frozen group.")
        originals = {c.original_sha256 for c in render.cases}
        if any(p.original_sha256 not in originals for p in approval.representative):
            _fail("template_review_required", "Representative PDFs do not belong to the selected render.")
        provenance.update({"template_approval": approval.model_dump(mode="json"),
                           "render_manifest_id": approval.render_manifest_id,
                           "template_set_sha256": render.template_set_sha256,
                           "asset_set_sha256": render.asset_set_sha256})
    return record, evidence, provenance


def evidence_input(evidence: EvidenceDocument, artifact_id: str, task: ReleaseTask) -> dict[str, Any]:
    """The sole input builder: an explicit text/geometry allowlist."""
    return {"input_version": "evidence-input-v1", "evidence_artifact_id": artifact_id, "task": task,
            "instruction": ("Copy visible fields with evidence and explicit uncertainty." if task == "visible_extraction"
                            else "Normalize visible fields with explicit date, currency and product rules."),
            "pages": [{"page_index": p.page_index, "width": p.width, "height": p.height,
                       "coordinate_origin": p.coordinate_origin, "coordinate_units": p.coordinate_units,
                       "words": [{"word_id": w.word_id, "line_id": w.line_id, "text": w.text,
                                  "bbox": w.bbox, "order": w.order} for w in p.words],
                       "cells": [{"cell_id": c.cell_id, "table_id": c.table_id, "row": c.row,
                                  "column": c.column, "text": c.text, "bbox": c.bbox,
                                  "word_ids": c.word_ids} for c in p.cells]} for p in evidence.pages]}


def _target_field(field: FieldValue, task: ReleaseTask, evidence: EvidenceDocument, sha: str) -> dict[str, Any]:
    # Optional unresolved fields retain status but no unsupported answer.
    resolved = visible_field_supported(field, evidence, sha) if task == "visible_extraction" else field.status == "resolved"
    result: dict[str, Any] = {"raw": field.raw if resolved else None, "status": field.status,
                              "evidence": [r.model_dump(mode="json") for r in field.evidence] if resolved else []}
    if task == "normalization":
        result.update({"value": field.value if resolved else None, "rule_version": field.rule_version})
    else:
        result["reason"] = field.reason
    return result


def _target(record: StatementRecord, task: ReleaseTask, evidence: EvidenceDocument, sha: str) -> dict[str, Any]:
    accounts = []
    for i, account in enumerate(record.accounts):
        account_id = f"account-{i}"
        rows = []
        for j, row in enumerate(account.rows):
            # Currency may be inherited from account context and signs calculated.
            omitted = {"signed_amount", "posted_currency", "original_currency"} if task == "visible_extraction" else set()
            fields = {name: _target_field(getattr(row, name), task, evidence, sha) for name in type(row).model_fields
                      if isinstance(getattr(row, name), FieldValue) and name not in omitted}
            rows.append({"row_id": f"row-{i}-{j}", "account_id": account_id,
                         "fields": fields, "row_status": row.row_status})
        fields = {name: _target_field(getattr(account, name), task, evidence, sha)
                  for name in ("account_label", "currency", "opening_balance", "closing_balance")
                  if task == "normalization" or getattr(account, name).raw is not None
                  or getattr(account, name).status != "resolved"}
        accounts.append({"account_id": account_id, "product": account.product, "fields": fields, "rows": rows})
    return {"target_version": "statement-target-v1", "task": task, "accounts": accounts,
            "institution": _target_field(record.institution, task, evidence, sha),
            "period_start": _target_field(record.period_start, task, evidence, sha),
            "period_end": _target_field(record.period_end, task, evidence, sha)}


def export_dataset(
    session: StoreSession, manifest_id: str, selections: list[ReleaseSelection], *,
    purpose: ReleasePurpose, task: ReleaseTask, release_id: str | None = None,
) -> ReleaseResult:
    """Export exact labels; record gate exclusions and fail on empty output.

    Schema, integrity and split conflicts fail the whole operation. Permission,
    review and task gates exclude affected documents. No silent truncation occurs.
    """
    if purpose not in ("fixture_test", "private_benchmark", "training", "redistribution") or task not in (
        "visible_extraction", "normalization"
    ):
        _fail("invalid_selection", "The release purpose or task is unsupported.")
    if not selections or len(selections) > MAX_SELECTIONS:
        _fail("invalid_selection", "Selections are empty or exceed the bound.")
    selections = [_validate(ReleaseSelection, s) for s in selections]
    if len({s.document_id for s in selections}) != len(selections):
        _fail("invalid_selection", "A document is selected more than once.")
    split_ref, frozen = _frozen(session, manifest_id)
    grouping_ref = session.get_named("split_grouping", manifest_id)
    if any(g.document_ids for g in frozen.groups):
        if grouping_ref is None or session.read_json(grouping_ref.sha256).get("grouping_complete") is not True:
            _fail("grouping_unresolved", "Completed real grouping provenance is required.")
    buffers: dict[str, bytearray] = {split: bytearray() for split in ("train", "dev", "test")}
    included = []
    excluded = []
    total_bytes = 0
    originals: set[str] = set()
    excludable = {"permission_blocked", "fixture_origin_blocked", "review_required",
                  "template_review_required", "task_ineligible", "input_ineligible"}
    for selection in selections:
        try:
            record, evidence, provenance = selected_gold(session, selection, frozen, purpose=purpose)
            _eligible(record, evidence, selection.evidence_artifact_id, task)
            if task == "normalization":
                provenance.update(_check_normalization(session, record, provenance))
            if record.original_sha256 in originals:
                _fail("split_conflict", "The same original is selected more than once.")
            originals.add(record.original_sha256)
            example = {"example_version": "release-example-v1", "example_id": identity(selection),
                       "input": evidence_input(evidence, selection.evidence_artifact_id, task),
                       "target": _target(record, task, evidence, selection.evidence_artifact_id)}
            payload = canonical_json(example) + b"\n"
            total_bytes += len(payload)
            if total_bytes > session.config.limits.max_worker_output_bytes:
                _fail("release_size_limit", "The release exceeds its configured byte bound.")
            buffers[provenance["split"]].extend(payload)
            included.append({**provenance, "example_sha256": identity(example),
                             "rows": sum(len(a.rows) for a in record.accounts), "language": record.language,
                             "products": sorted({a.product for a in record.accounts}),
                             "backend": evidence.backend, "backend_version": evidence.backend_version,
                             "adapter": record.adapter, "ruleset_version": record.ruleset_version,
                             "record_contract_version": record.contract_version,
                             "evidence_contract_version": evidence.contract_version})
        except FinlabError as exc:
            if exc.code not in excludable:
                raise
            excluded.append({"selection": selection.model_dump(mode="json"), "reason": exc.code})
    if not included:
        _fail("empty_release", "No selected document is eligible; no release was published.")
    label = ("FIXTURE_ONLY_NOT_TRAINING_READY" if purpose == "fixture_test" else
             "PRIVATE_BENCHMARK_ONLY" if purpose == "private_benchmark" else "PERMISSIONED_HUMAN_REVIEWED")
    contents: dict[str, bytes] = {f"{split}.jsonl": bytes(payload) for split, payload in buffers.items()}
    refs = {name: session.publish_bytes(payload, "application/x-ndjson") for name, payload in contents.items()}
    fingerprint = source_fingerprint()
    release_key = identity({"split_manifest": split_ref.sha256, "selections": [s.model_dump(mode="json") for s in selections],
                            "purpose": purpose, "task": task, "included": included, "source_fingerprint": fingerprint})
    release_id = release_id or release_key
    _identifier(release_id)
    manifest = {"release_version": "release-v1", "release_id": release_id, "purpose": purpose,
                "task": task, "label": label, "created_at": utc_now(), "release_key": release_key,
                "split_manifest_id": manifest_id, "split_manifest_sha256": split_ref.sha256,
                "grouping_artifact_id": grouping_ref.sha256 if grouping_ref else None,
                "source_fingerprint": fingerprint, "included": included, "excluded": excluded,
                "eligible_count": len(included), "excluded_count": len(excluded),
                "split_counts": {split: sum(p["split"] == split for p in included) for split in buffers},
                "files": {name: ref.model_dump(mode="json") for name, ref in refs.items()},
                "known_gaps": ["Fixture results do not establish real-bank performance.",
                               "Approval records attest review; code cannot prove attention.",
                               "Oversized/unresolved required inputs are excluded without truncation."]}
    existing = session.get_named("release", release_id)
    if existing is not None:
        if session.read_json(existing.sha256).get("release_key") != release_key:
            _fail("release_conflict", "The immutable release ID selects different inputs.")
        ref = existing
        contents["manifest.json"] = session.read_bytes(ref.sha256, max_bytes=session.config.limits.max_worker_output_bytes)
    else:
        contents["manifest.json"] = canonical_json(manifest)
        ref = session.publish_bytes(contents["manifest.json"], "application/json")
    parts = ("fixtures" if purpose == "fixture_test" else "releases", release_id)
    path = session.export_bundle(parts, contents)
    session.put_named("release", release_id, ref)
    return ReleaseResult(release_id=release_id, manifest=ref, bundle_path=path,
                         eligible_count=len(included), excluded_count=len(excluded), label=label)


class RecipeTemplateApproval(ContractModel):
    approval_version: Literal["scale-template-approval-v1"] = "scale-template-approval-v1"
    recipe_id: str = Field(min_length=1, max_length=80)
    frozen_recipe_artifact_id: str = Field(pattern=SHA)
    template_set_sha256: str = Field(pattern=SHA)
    asset_set_sha256: str = Field(pattern=SHA)
    family_mapping_sha256: str = Field(pattern=SHA)
    variants: tuple[str, ...] = Field(default=(), max_length=4)
    transforms_version: str | None = None
    reviewer_id: str = Field(min_length=1, max_length=80)
    method: Literal["independent_review", "single_annotator_two_pass"]
    human_reviewed: Literal[True]
    visible_fields_checked: Literal[True]
    rows_checked: Literal[True]
    representative: list[dict[str, Any]] = Field(min_length=1, max_length=128)
    findings: list[str] = Field(default_factory=list, max_length=128)
    unresolved_findings: list[str] = Field(default_factory=list, max_length=128)
    claim_source: Literal["operator_declared"] = "operator_declared"
    tool_verified_human_attention: Literal[False] = False
    reviewed_at: str


def recipe_family_mapping(recipe: Any) -> list[dict[str, Any]]:
    """Compact global grouping, frozen before cases or variants are generated."""
    return [{"family_id": f.family_id, "layout": f.layout,
             "group_id": f.group_id, "split": f.split,
             "template_options": getattr(f, "template_options", {}),
             "profile_approval_artifact_id": getattr(f, "profile_approval_artifact_id", None)}
            for f in recipe.families]



def _transforms_version(variants: tuple[str, ...]) -> str | None:
    if not variants:
        return None
    from finlab.synth.variants import TRANSFORMS_VERSION
    return TRANSFORMS_VERSION


def _variant_representative(result: Any) -> dict[str, str | None]:
    return {"case_id": result.case_id, "original_sha256": result.original_sha256,
            "document_id": result.document_id, "render_manifest_id": result.render_manifest_id,
            "evidence_artifact_id": result.evidence_artifact_id,
            "alignment_manifest_id": result.alignment_manifest_id,
            "alignment_record_id": result.alignment_record_id}

def approve_recipe_templates(
    session: StoreSession, recipe_id: str, *, reviewer_id: str,
    method: Literal["independent_review", "single_annotator_two_pass"],
    human_reviewed: bool, representative_case_indices: list[int],
    visible_fields_checked: bool, rows_checked: bool,
    findings: list[str], unresolved_findings: list[str],
) -> ArtifactRef:
    """Register an operator attestation; never infer human attention or approval."""
    from finlab.scale import frozen_recipe
    from finlab.shards import load_scale_case, load_scale_variant

    if (human_reviewed is not True or visible_fields_checked is not True
            or rows_checked is not True or unresolved_findings or not reviewer_id.strip()):
        _fail("template_review_required", "Complete explicit human template review is required.")
    if (not 1 <= len(representative_case_indices) <= 128
            or len(set(representative_case_indices)) != len(representative_case_indices)):
        _fail("invalid_selection", "Representative case indices are empty, repeated or oversized.")
    freeze_ref, frozen, recipe = frozen_recipe(session, recipe_id)
    verify_recipe_references(session, recipe, purpose="fixture_test")
    representatives = []
    for index in representative_case_indices:
        ref, case, result, _ = load_scale_case(session, recipe_id, index)
        representative = {"case_index": index, "case_record_artifact_id": ref.sha256,
            "family_id": case.family_id, "document_id": result.document_id,
            "original_sha256": result.original_sha256,
            "render_manifest_id": result.render_manifest_id,
            "evidence_artifact_id": result.evidence_artifact_id, "variants": {}}
        for preset in recipe.variants:
            _, _, variant, _ = load_scale_variant(session, recipe_id, index, preset)
            representative["variants"][preset] = _variant_representative(variant)
        representatives.append(representative)
    if {r["family_id"] for r in representatives} != {f.family_id for f in recipe.families}:
        _fail("template_review_required", "Representatives must cover every declared family.")
    approval = _validate(RecipeTemplateApproval, {
        "recipe_id": recipe_id, "frozen_recipe_artifact_id": freeze_ref.sha256,
        "template_set_sha256": frozen.template_set_sha256,
        "asset_set_sha256": frozen.asset_set_sha256,
        "family_mapping_sha256": identity(recipe_family_mapping(recipe)),
        "variants": recipe.variants, "transforms_version": _transforms_version(recipe.variants),
        "reviewer_id": reviewer_id, "method": method, "human_reviewed": human_reviewed,
        "visible_fields_checked": visible_fields_checked, "rows_checked": rows_checked,
        "representative": representatives, "findings": findings,
        "unresolved_findings": unresolved_findings, "reviewed_at": utc_now()})
    if any(not isinstance(f, str) or len(f) > 2000 for f in findings):
        _fail("invalid_selection", "Template findings exceed the text bound.")
    payload = canonical_json(approval)
    if len(payload) > MAX_SELECTION_BYTES:
        _fail("invalid_selection", "Template review exceeds its byte bound.")
    ref = session.publish_bytes(payload, "application/json")
    session.put_named("scale_template_approval", ref.sha256, ref)
    return ref


def verify_recipe_approval(
    session: StoreSession, recipe_id: str, sha: str, *, verify_representatives: bool = True,
) -> RecipeTemplateApproval:
    from finlab.scale import frozen_recipe
    from finlab.shards import load_scale_case, load_scale_variant

    approval = _load_model(session, sha, RecipeTemplateApproval)
    registered = session.get_named("scale_template_approval", sha)
    freeze_ref, frozen, recipe = frozen_recipe(session, recipe_id)
    if (registered is None or registered.sha256 != sha or approval.recipe_id != recipe_id
            or approval.frozen_recipe_artifact_id != freeze_ref.sha256
            or approval.template_set_sha256 != frozen.template_set_sha256
            or approval.asset_set_sha256 != frozen.asset_set_sha256
            or approval.family_mapping_sha256 != identity(recipe_family_mapping(recipe))
            or approval.variants != recipe.variants
            or approval.transforms_version != _transforms_version(recipe.variants)
            or approval.unresolved_findings or not approval.reviewer_id.strip()):
        _fail("template_review_required", "Exact registered recipe approval is incompatible.")
    if not verify_representatives:
        if {r.get("family_id") for r in approval.representative} != {f.family_id for f in recipe.families}:
            _fail("template_review_required", "Recipe approval omits a declared family.")
        return approval
    verify_recipe_references(session, recipe, purpose="fixture_test")
    covered = set()
    for representative in approval.representative:
        index = representative.get("case_index")
        ref, case, result, _ = load_scale_case(session, recipe_id, index)
        expected = {"case_index": index, "case_record_artifact_id": ref.sha256,
            "family_id": case.family_id, "document_id": result.document_id,
            "original_sha256": result.original_sha256,
            "render_manifest_id": result.render_manifest_id,
            "evidence_artifact_id": result.evidence_artifact_id, "variants": {}}
        for preset in recipe.variants:
            _, _, variant, _ = load_scale_variant(session, recipe_id, index, preset)
            expected["variants"][preset] = _variant_representative(variant)
        if representative != expected:
            _fail("integrity_failure", "Recipe approval representative provenance differs.")
        covered.add(case.family_id)
    if covered != {f.family_id for f in recipe.families}:
        _fail("template_review_required", "Recipe approval omits a declared family.")
    return approval


def verify_recipe_template_selection(
    session: StoreSession, recipe_id: str, case_index: int, approval_sha: str,
    selection: ReleaseSelection, frozen: FrozenSplitManifest, *, preset: str | None = None,
) -> dict[str, Any]:
    """Explicit global path retains the per-case legacy split and render checks."""
    from finlab.scale import frozen_recipe
    from finlab.shards import load_scale_case, load_scale_variant

    approval = verify_recipe_approval(session, recipe_id, approval_sha, verify_representatives=False)
    _, case, result, legacy = (load_scale_case(session, recipe_id, case_index) if preset is None
                               else load_scale_variant(session, recipe_id, case_index, preset))
    _, freeze, _ = frozen_recipe(session, recipe_id)
    if (frozen != legacy or selection.document_id != result.document_id
            or selection.evidence_artifact_id != result.evidence_artifact_id
            or selection.group_id != case.group_id):
        _fail("split_conflict", "Global approval case differs from selected evidence or split.")
    if (selection.alignment_manifest_artifact_id is not None
            and (selection.alignment_manifest_artifact_id != result.alignment_manifest_id
                 or selection.record_artifact_id != result.alignment_record_id)):
        _fail("integrity_failure", "Global fixture selection differs from its registered alignment.")
    return {"global_template_approval_artifact_id": approval_sha,
            "template_review_claim_source": approval.claim_source,
            "template_review_attention_verified": approval.tool_verified_human_attention,
            "frozen_recipe_artifact_id": approval.frozen_recipe_artifact_id,
            "render_manifest_id": result.render_manifest_id,
            "template_set_sha256": freeze.template_set_sha256,
            "asset_set_sha256": freeze.asset_set_sha256,
            "currency_snapshot_artifact_id": freeze.currency_snapshot_artifact_id}


def verify_recipe_references(
    session: StoreSession, recipe: Any, *, purpose: ReleasePurpose,
) -> None:
    """Reference layout approval does not grant training or publication rights."""
    for family in recipe.families:
        approval_sha = getattr(family, "profile_approval_artifact_id", None)
        if approval_sha is None:
            continue
        from finlab.formats.models import FormatApproval
        from finlab.formats.registry import validate_approval

        approval = _load_model(session, approval_sha, FormatApproval)
        validate_approval(session, approval_sha, document_id=approval.document_id,
            profile_artifact_id=approval.profile_artifact_id, template_layout=family.layout,
            template_family_id=family.family_id, group_id=family.group_id)
        # The generated fixture original is fictional. Its reference geometry may
        # come from a real locally permitted document, so reference access is the
        # relevant fixture gate; fixture-origin restrictions apply to output PDFs.
        reference_purpose = "private_benchmark" if purpose == "fixture_test" else purpose
        _permission_audit(session, approval.document_id, reference_purpose)
