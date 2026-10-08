"""Finite fictional dataset production, initiated by the local operator.

This produces ordinary candidate artifacts and fixture-only exports. It does not
run a test suite, manufacture reviews, or certify confinement/model accuracy.
Detailed records and scores remain in the store; terminal summaries use IDs.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from finlab.errors import FinlabError
from finlab.util import canonical_json, identity, source_fingerprint, utc_now

if TYPE_CHECKING:
    from finlab.store import StoreSession
    from finlab.synth.spec import SynthSpec


def run_fictional(session: StoreSession, spec: SynthSpec) -> dict[str, Any]:
    """Freeze, generate, intake, align, export and score a single declared batch.

    The fixture label and parser prediction are separate exact artifacts. A
    release/evaluation refusal is recorded honestly; storage/integrity failures
    stop the operation. No automatic retry, fault injection or review auto-pass.
    """
    from finlab.csv_export import export_document
    from finlab.evaluate import EvaluationPair, save_evaluation
    from finlab.platforms.runtime import readiness
    from finlab.release import ReleaseSelection, export_dataset, freeze_synthetic_splits
    from finlab.sources import import_source
    from finlab.synth.service import generate_synthetic
    from finlab.synth.spec import spec_identity

    session.guard(write=True)
    inspection = readiness(session)
    manifest_id = "synth-" + identity([spec_identity(spec), source_fingerprint()])[:24]
    frozen = freeze_synthetic_splits(session, spec, manifest_id=manifest_id)
    # Ordinary production copies exercise the same subsequent source intake;
    # this is one run, not an automated idempotence/fault test suite.
    run = generate_synthetic(session, manifest_id, spec=spec, copy_to_source="fictional-pilot")
    imported = import_source(session, session.config.source("fictional-pilot"))
    selections: list[ReleaseSelection] = []
    pairs: list[EvaluationPair] = []
    companions: list[dict[str, str]] = []
    for case in run.cases:
        if case.draft_artifact_id is not None:
            export_document(session, case.document_id, state="draft",
                            draft_artifact_id=case.draft_artifact_id)
            companions.append({"document_id": case.document_id, "state": "draft"})
        if (case.alignment_manifest_id is None or case.alignment_record_id is None
                or case.evidence_artifact_id is None):
            continue
        export_document(session, case.document_id, state="fixture_reference",
                        alignment_manifest_artifact_id=case.alignment_manifest_id)
        companions.append({"document_id": case.document_id, "state": "fixture_reference"})
        selected = ReleaseSelection(
            document_id=case.document_id, evidence_artifact_id=case.evidence_artifact_id,
            record_artifact_id=case.alignment_record_id,
            review_revision_artifact_id=None,
            alignment_manifest_artifact_id=case.alignment_manifest_id,
            template_approval_artifact_id=None, group_id=case.group_id)
        selections.append(selected)
        if case.draft_artifact_id is not None:
            pairs.append(EvaluationPair(
                gold=selected, prediction_record_artifact_id=case.draft_artifact_id,
                prediction_evidence_artifact_id=case.evidence_artifact_id))

    report: dict[str, Any] = {
        "contract_version": "fictional-pilot-report-v1", "created_at": utc_now(),
        "split_manifest_id": manifest_id, "split_manifest_artifact_id": frozen.sha256,
        "render_manifest_artifact_id": run.render_manifest_id,
        "fixture_status": "FIXTURE_ONLY_NOT_TRAINING_READY",
        "case_counts": run.counts, "declared_cases": len(spec.cases),
        "observed_cases": len(run.cases), "companions": companions,
        "source_import": {"status": imported.status, "imported": imported.imported,
                          "skipped": imported.skipped, "issues": list(imported.issues)},
        "runtime_inspection": inspection,
        "human_review": "not_recorded", "execution_verified_by_build": False,
        "release": "not_produced", "evaluation": "not_produced", "issues": [],
    }
    if selections:
        try:
            released = export_dataset(session, manifest_id, selections,
                                      purpose="fixture_test", task="visible_extraction")
            # Store the release object separately; do not echo examples or paths.
            report["release"] = "produced"
            report["release_manifest_artifact_id"] = released.manifest.sha256
            report["release_eligible_count"] = released.eligible_count
            report["release_excluded_count"] = released.excluded_count
        except FinlabError as exc:
            if exc.exit_code != 6:
                raise
            report["release"] = "blocked"
            report["issues"].append(exc.code)
    if pairs:
        try:
            evaluated = save_evaluation(session, pairs, manifest_id=manifest_id,
                                        task="normalization")
            report["evaluation"] = "produced"
            report["evaluation_artifact_id"] = evaluated.sha256
        except FinlabError as exc:
            if exc.exit_code != 6:
                raise
            report["evaluation"] = "blocked"
            report["issues"].append(exc.code)
    report["status"] = (
        "completed" if report["release"] == "produced" and report["evaluation"] == "produced"
        and run.counts.get("aligned", 0) == len(spec.cases)
        and report.get("release_excluded_count", 0) == 0
        and imported.status == "available" else "partial")
    reference = session.publish_bytes(canonical_json(report), "application/json")
    session.put_named("pilot_reports", reference.sha256, reference)
    return {key: report[key] for key in (
        "status", "split_manifest_id", "case_counts", "declared_cases", "observed_cases",
        "fixture_status", "human_review", "release", "evaluation", "issues")} | {
        "report_artifact_id": reference.sha256, "execution_verified_by_build": False}
