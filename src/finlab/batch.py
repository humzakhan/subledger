"""Finite one-document coordination: confined native intake, draft normalization."""

from __future__ import annotations

import sys
from importlib.metadata import PackageNotFoundError, version

from pydantic import ValidationError

from finlab.contracts import CONTRACT_VERSION, EvidenceDocument, StageResult
from finlab.errors import FinlabError
from finlab.platforms.runtime import POLICY_VERSION, readiness, run_worker
from finlab.store import StoreSession
from finlab.util import canonical_json, identity


def process_document(session: StoreSession, document_id: str, *, adapter: str = "generic-v1") -> StageResult:
    """Never promote a draft to gold; cache only exact verified dependencies."""
    from finlab.extract import extract_draft
    from finlab.normalize import load_currency_snapshot, normalize_record
    from finlab.util import source_fingerprint

    session.guard(write=True)
    session.check_cancelled()
    document = session.document(document_id)
    if session.effective_permission(document_id, "access") != "permitted":
        raise FinlabError("permission_denied", "Document access is not permitted.", exit_code=6)
    if adapter != "generic-v1":
        raise FinlabError("unsupported_adapter", "Only the declared generic adapter is implemented.", exit_code=2)
    original = session.verify_object(document["original_sha256"])
    if original.size_bytes > session.config.limits.max_pdf_bytes:
        raise FinlabError("size_limit", "Original exceeds the PDF byte limit.", exit_code=5)
    snapshot = session.publish_file(session.config.normalization.currency_snapshot,
                                    "application/json", max_bytes=1_048_576)
    inspection = readiness(session)
    try:
        backend = version("pdfplumber")
    except PackageNotFoundError as exc:
        raise FinlabError("backend_missing", "Native intake dependency metadata is unavailable.") from exc
    ocr_metadata = None
    if session.config.intake.ocr_backend == "docling":
        from finlab.ocr import inspect_model_bundle
        from finlab.platforms.runtime import _setup
        from pathlib import Path

        pin = session.config.intake.ocr_manifest_sha256
        if pin is None:
            raise FinlabError("ocr_manifest_required", "Pin the prefetched OCR manifest before processing.", exit_code=2)
        model_path = Path(_setup(session)["runtime_root"]) / session.config.intake.ocr_artifacts_subdir
        ocr_metadata = inspect_model_bundle(model_path, expected_manifest_sha256=pin)
    dependencies = {"stage": "native-draft-v1", "document_id": document_id,
        "inputs": [original.sha256, snapshot.sha256], "contract_version": CONTRACT_VERSION,
        "source_fingerprint": source_fingerprint(), "backend": "pdfplumber", "backend_version": backend,
        "python": list(sys.version_info[:3]), "adapter": adapter,
        "ruleset_version": session.config.normalization.ruleset_version,
        "intake": session.config.intake.model_dump(mode="json"),
        "ocr_metadata": ocr_metadata,
        "limits": session.config.limits.model_dump(mode="json"),
        "executor_policy": POLICY_VERSION, "runtime_identity": inspection["runtime_identity"],
        "executor_policy_fingerprint": inspection["policy_fingerprint"]}
    key = identity(dependencies)
    cached = session.find_stage(key)
    if cached is not None and cached.status in {"succeeded", "partial"}:
        if set(cached.artifacts) != {"evidence", "draft", "dependencies"}:
            raise FinlabError("integrity_failure", "Cached stage has an incompatible output declaration.")
        return cached
    artifacts = {}
    try:
        dependency_ref = session.publish_bytes(canonical_json(dependencies), "application/json")
        artifacts["dependencies"] = dependency_ref
        outputs = run_worker(session, task="intake", inputs={"original": session.object_path(original.sha256)},
            options={"document_id": document_id, "original_sha256": original.sha256,
                     "limits": session.config.limits.model_dump(mode="json")})
        session.check_cancelled()
        evidence_ref = session.publish_file(outputs["evidence"], "application/json")
        evidence = EvidenceDocument.model_validate(session.read_json(evidence_ref.sha256))
        if evidence.document_id != document_id or evidence.original_sha256 != original.sha256:
            raise FinlabError("evidence_mismatch", "Worker evidence belongs to a different input.")
        if evidence.backend != "pdfplumber" or evidence.backend_version != backend:
            raise FinlabError("runtime_backend_mismatch", "Worker backend differs from the declared cache dependency.")
        if evidence.status == "needs_ocr" and ocr_metadata is not None:
            session.put_named("native_evidence", key, evidence_ref)
            outputs = run_worker(session, task="ocr", inputs={"original": session.object_path(original.sha256)},
                options={"document_id": document_id, "original_sha256": original.sha256,
                    "limits": session.config.limits.model_dump(mode="json"),
                    "artifacts_subdir": session.config.intake.ocr_artifacts_subdir,
                    "manifest_sha256": ocr_metadata["manifest_sha256"]})
            session.check_cancelled()
            evidence_ref = session.publish_file(outputs["evidence"], "application/json")
            evidence = EvidenceDocument.model_validate(session.read_json(evidence_ref.sha256))
            if (evidence.document_id != document_id or evidence.original_sha256 != original.sha256
                    or evidence.backend != ocr_metadata["backend"]
                    or evidence.backend_version != ocr_metadata["backend_version"]
                    or evidence.backend_options != ocr_metadata["backend_options"]):
                raise FinlabError("runtime_backend_mismatch", "OCR evidence differs from the pinned dependency.")
        artifacts["evidence"] = evidence_ref
        currency_snapshot = load_currency_snapshot(session.object_path(snapshot.sha256))
        draft = extract_draft(evidence, evidence_ref.artifact_id, adapter=adapter)
        normalized = normalize_record(draft, currency_snapshot=currency_snapshot)
        session.check_cancelled()
        if (normalized.document_id != document_id or normalized.original_sha256 != original.sha256
                or normalized.evidence_artifact_id != evidence_ref.artifact_id or normalized.state != "draft"):
            raise FinlabError("draft_mismatch", "Normalized draft changed its input identity or review state.")
        artifacts["draft"] = session.publish_bytes(canonical_json(normalized), "application/json")
        issues = sorted(set(evidence.issues + normalized.issues))
        status = "succeeded" if normalized.status == "complete" else "partial"
        result = StageResult(stage_key=key, stage="native-draft-v1", status=status,
                             artifacts=artifacts, issues=issues)
    except ValidationError as exc:
        result = StageResult(stage_key=key, stage="native-draft-v1", status="failed",
                             artifacts=artifacts, issues=["invalid_worker_contract"])
        session.save_stage(document_id, result)
        raise FinlabError("invalid_worker_contract", "Worker output does not satisfy the evidence contract.", exit_code=5) from exc
    except FinlabError as exc:
        # Storage/integrity failures propagate without attempting another publication.
        if exc.code in {"storage_unavailable", "integrity_failure", "volume_mismatch", "dataset_mismatch", "recovery_blocked", "command_cancelled"}:
            raise
        result = StageResult(stage_key=key, stage="native-draft-v1", status="blocked" if exc.exit_code in {3, 4, 6} else "failed",
                             artifacts=artifacts, issues=[exc.code])
        session.save_stage(document_id, result)
        return result
    session.check_cancelled()
    session.save_stage(document_id, result)
    return result
