"""Per-document JSON + `transactions-v1` CSV companions for one exact selection.

The CSV is a lossy, flat view of a `StatementRecord`; `record.json` stays the
complete record (balances, FX rate, fee, extensions, evidence, issues). Every
export names one immutable selection by hash: a draft artifact, an approved
`ReviewRevision` artifact, or a synthetic `AlignmentManifest`. There is no
"latest" lookup. Only `access=permitted` is required: these are the operator's
own private companions, so unknown training/redistribution permission does not
block them. Dataset release gates live in `finlab.release`.
"""

from __future__ import annotations

import csv
import hashlib
import io
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from pydantic import ValidationError

from finlab.contracts import (
    FieldValue,
    RecordState,
    ReviewRevision,
    StageResult,
    StatementRecord,
    Transaction,
)
from finlab.errors import FinlabError
from finlab.util import canonical_json

CSV_CONTRACT = "transactions-v1"
MANIFEST_CONTRACT = "document-export-v1"
MAX_CSV_ROWS = 20_000

HEADER: tuple[str, ...] = (
    "document_id", "account_id", "section_id", "row_id",
    "transaction_date_raw", "transaction_date", "transaction_date_status",
    "posting_date_raw", "posting_date", "posting_date_status",
    "value_date_raw", "value_date", "value_date_status",
    "description", "description_status",
    "debit_raw", "debit_status", "credit_raw", "credit_status",
    "amount_raw", "amount_status",
    "signed_amount", "signed_amount_status", "sign_convention",
    "posted_currency", "posted_currency_status",
    "original_amount_raw", "original_amount", "original_amount_status",
    "original_currency", "original_currency_status",
    "running_balance_raw", "running_balance", "running_balance_status",
    "evidence_refs", "row_status", "record_state",
)
assert len(HEADER) == 37  # noqa: S101 - pinned contract shape, checked at import

# Transaction attributes whose evidence is listed in `evidence_refs`, in column order.
_EVIDENCE_FIELDS = (
    "transaction_date", "posting_date", "value_date", "description", "debit", "credit",
    "amount", "signed_amount", "posted_currency", "original_amount", "original_currency",
    "running_balance",
)

ExportState = Literal["draft", "reviewed", "fixture_reference"]


@dataclass(frozen=True)
class DocumentExport:
    path: Path
    manifest: dict[str, Any]


def _resolved(field: FieldValue) -> str:
    """Normalized value only when resolved; otherwise an empty cell (see status)."""
    return field.value if field.status == "resolved" and field.value is not None else ""


def _raw(field: FieldValue) -> str:
    return "" if field.raw is None else field.raw


def _evidence_cell(row: Transaction) -> str:
    refs: list[dict[str, Any]] = []
    for name in _EVIDENCE_FIELDS:
        for ref in getattr(row, name).evidence:
            refs.append({"field": name, "artifact_id": ref.artifact_id,
                         "page_index": ref.page_index, "token_ids": list(ref.token_ids)})
    return canonical_json(refs).decode("utf-8")


def _cells(document_id: str, row: Transaction, record_state: RecordState) -> list[str]:
    def triple(name: str) -> list[str]:
        field = getattr(row, name)
        return [_raw(field), _resolved(field), field.status]

    def raw_status(name: str) -> list[str]:
        field = getattr(row, name)
        return [_raw(field), field.status]

    return [
        document_id, row.account_id, row.section_id, row.row_id,
        *triple("transaction_date"), *triple("posting_date"), *triple("value_date"),
        # Descriptions are verbatim printed text, including accents and newlines.
        _raw(row.description), row.description.status,
        *raw_status("debit"), *raw_status("credit"), *raw_status("amount"),
        _resolved(row.signed_amount), row.signed_amount.status, row.sign_convention or "",
        _resolved(row.posted_currency), row.posted_currency.status,
        *triple("original_amount"),
        _resolved(row.original_currency), row.original_currency.status,
        *triple("running_balance"),
        _evidence_cell(row), row.row_status, record_state,
    ]


def _rows(record: StatementRecord) -> Iterator[Transaction]:
    for account in record.accounts:
        for row in account.rows:
            if (row.account_id, row.section_id) != (account.account_id, account.section_id):
                raise FinlabError("invalid_record", "A row belongs to a different account section.")
            yield row


def transactions_csv(record: StatementRecord, *, record_state: RecordState) -> bytes:
    """Serialize one row per transaction across all accounts; header-only when none.

    UTF-8 without BOM, comma delimiter, RFC 4180 quoting (`QUOTE_MINIMAL`,
    doubled quotes) and deliberate LF record endings. Null means an empty cell;
    the matching `*_status` column says why.
    """
    if record.state != record_state:
        raise FinlabError("record_state_mismatch", "Record state differs from the export state.")
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, delimiter=",", quotechar='"', quoting=csv.QUOTE_MINIMAL,
                        doublequote=True, lineterminator="\n", strict=True)
    writer.writerow(HEADER)
    count = 0
    for row in _rows(record):
        count += 1
        if count > MAX_CSV_ROWS:
            raise FinlabError("record_limit", "Record exceeds the CSV row limit.", exit_code=5)
        writer.writerow(_cells(record.document_id, row, record_state))
    return buffer.getvalue().encode("utf-8")


def _read_record(session: Any, sha256: str) -> tuple[StatementRecord, bytes]:
    payload = session.read_bytes(sha256)
    try:
        record = StatementRecord.model_validate(session.read_json(sha256))
    except ValidationError as exc:
        raise FinlabError("invalid_artifact", "Selected record is not a statement record.") from exc
    return record, payload


def _select_draft(session: Any, document_id: str, draft_artifact_id: str) -> dict[str, Any]:
    stages: list[StageResult] = session.stages(document_id)
    matches = [stage for stage in stages if "draft" in stage.artifacts
               and stage.artifacts["draft"].sha256 == draft_artifact_id
               and stage.status in ("succeeded", "partial")]
    if not matches:
        raise FinlabError("unknown_selection", "Draft is not a completed stage of this document.", exit_code=2)
    return {"kind": "draft", "draft_artifact_id": draft_artifact_id,
            "stage_keys": sorted(stage.stage_key for stage in matches),
            "record_artifact_id": draft_artifact_id, "review_state": "unreviewed_draft",
            "bundle": ("drafts", document_id, draft_artifact_id)}


def _select_revision(session: Any, document_id: str, revision_artifact_id: str) -> dict[str, Any]:
    try:
        revision = ReviewRevision.model_validate(session.read_json(revision_artifact_id))
    except ValidationError as exc:
        raise FinlabError("invalid_artifact", "Selection is not a review revision.") from exc
    if revision.method == "fixture_authored":
        raise FinlabError("not_reviewed", "Fixture revisions never enter the reviewed namespace.", exit_code=2)
    named = session.get_named("review_revisions", revision.revision_id)
    if named is None or named.sha256 != revision_artifact_id:
        raise FinlabError("unknown_selection", "Revision is not a registered approval.", exit_code=2)
    attestation_ref = session.get_named("review_attestations", revision.revision_id)
    if attestation_ref is None:
        raise FinlabError("unknown_selection", "Revision has no recorded review attestation.", exit_code=2)
    attestation = session.read_json(attestation_ref.sha256)
    if attestation.get("revision_artifact_id") != revision_artifact_id:
        raise FinlabError("integrity_failure", "Review attestation names another revision.")
    if revision.document_id != document_id:
        raise FinlabError("unknown_selection", "Revision belongs to another document.", exit_code=2)
    return {"kind": "review_revision", "revision_artifact_id": revision_artifact_id,
            "revision_id": revision.revision_id, "review_method": revision.method,
            "rubric_version": revision.rubric_version,
            "attestation_artifact_id": attestation_ref.sha256,
            "review_issue_count": len(revision.issues),
            "record_artifact_id": revision.record_artifact_id,
            "evidence_artifact_id": revision.evidence_artifact_id,
            "original_sha256": revision.original_sha256, "review_state": "reviewed",
            "bundle": ("reviewed", document_id, revision.revision_id)}


def _select_alignment(session: Any, document_id: str, manifest_artifact_id: str) -> dict[str, Any]:
    from finlab.synth.records import AlignmentManifest

    try:
        manifest = AlignmentManifest.model_validate(session.read_json(manifest_artifact_id))
    except ValidationError as exc:
        raise FinlabError("invalid_artifact", "Selection is not a synthetic alignment manifest.") from exc
    if manifest.document_id != document_id:
        raise FinlabError("unknown_selection", "Alignment belongs to another document.", exit_code=2)
    return {"kind": "alignment_manifest", "alignment_manifest_artifact_id": manifest_artifact_id,
            "record_artifact_id": manifest.record_artifact_id,
            "evidence_artifact_id": manifest.evidence_artifact_id,
            "original_sha256": manifest.original_sha256,
            "truth_artifact_id": manifest.truth_artifact_id,
            "render_manifest_id": manifest.render_manifest_id,
            "group_id": manifest.group_id, "split": manifest.split,
            "alignment_rule_version": manifest.rule_version,
            "human_approved": False, "review_state": "fixture_reference",
            "bundle": ("fixtures", "documents", document_id, manifest_artifact_id)}


def export_document(session: Any, document_id: str, *, state: ExportState,
                    draft_artifact_id: str | None = None,
                    revision_artifact_id: str | None = None,
                    alignment_manifest_artifact_id: str | None = None) -> DocumentExport:
    """Write record.json, transactions.csv and document-manifest.json for one selection.

    Exactly one selector must be given and it must match `state`. The bundle is
    immutable: repeating the same export is idempotent; different bytes fail.
    """
    selectors = {"draft": draft_artifact_id, "reviewed": revision_artifact_id,
                 "fixture_reference": alignment_manifest_artifact_id}
    given = [name for name, value in selectors.items() if value is not None]
    if given != [state]:
        raise FinlabError("invalid_selection", "Give exactly the selector matching the export state.", exit_code=2)
    document = session.document(document_id)
    if session.effective_permission(document_id, "access") != "permitted":
        raise FinlabError("permission_required", "Document export requires access=permitted.", exit_code=6)

    if state == "draft":
        assert draft_artifact_id is not None
        selection = _select_draft(session, document_id, draft_artifact_id)
    elif state == "reviewed":
        assert revision_artifact_id is not None
        selection = _select_revision(session, document_id, revision_artifact_id)
    else:
        assert alignment_manifest_artifact_id is not None
        selection = _select_alignment(session, document_id, alignment_manifest_artifact_id)

    record, record_bytes = _read_record(session, selection["record_artifact_id"])
    if record.document_id != document_id or record.original_sha256 != document["original_sha256"]:
        raise FinlabError("integrity_failure", "Selected record names another document or original.")
    for key in ("evidence_artifact_id", "original_sha256"):
        expected = selection.get(key)
        actual = getattr(record, key)
        if expected is not None and expected != actual:
            raise FinlabError("integrity_failure", "Selection and record provenance differ.")
    csv_bytes = transactions_csv(record, record_state=state)

    bundle: tuple[str, ...] = selection.pop("bundle")
    files_meta = {name: {"sha256": _sha(data), "size_bytes": len(data)}
                  for name, data in (("record.json", record_bytes), ("transactions.csv", csv_bytes))}
    manifest = {
        "contract_version": MANIFEST_CONTRACT,
        "csv_contract_version": CSV_CONTRACT,
        "document_id": document_id,
        "original_sha256": record.original_sha256,
        "evidence_artifact_id": record.evidence_artifact_id,
        "record_artifact_id": selection["record_artifact_id"],
        "record_state": state,
        "record_status": record.status,
        "selection": selection,
        "files": files_meta,
        "row_count": sum(len(account.rows) for account in record.accounts),
        "account_count": len(record.accounts),
        "private": True,
        "notes": _notes(record, state),
    }
    manifest_bytes = canonical_json(manifest)
    path = session.export_bundle(bundle, {"record.json": record_bytes,
                                          "transactions.csv": csv_bytes,
                                          "document-manifest.json": manifest_bytes})
    return DocumentExport(path=path, manifest=manifest)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _notes(record: StatementRecord, state: ExportState) -> list[str]:
    notes = ["private_companion_not_a_dataset_release",
             "json_is_complete_record_csv_is_flat_view"]
    if state == "draft":
        notes.append("unreviewed_extraction_draft")
    if state == "fixture_reference":
        notes.append("fixture_reference_not_human_approved")
    if record.status != "complete":
        notes.append(f"record_status_{record.status}")
    return notes
