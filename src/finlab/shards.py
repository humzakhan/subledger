"""Bounded local scale release plans and resumable immutable per-split shards.

Only opaque summaries cross the coordinator boundary. Temporary files live under
its locked data root; publication copies and verifies bytes before named receipts.
No call in this module generates a document or manufactures human-reviewed gold.
"""
from __future__ import annotations

from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING, Any, Literal

from pydantic import Field

from finlab.contracts import ArtifactRef, ContractModel, EvidenceDocument, FrozenSplitManifest, StatementRecord
from finlab.errors import FinlabError
from finlab.release import (
    MAX_SELECTION_BYTES, ReleasePurpose, ReleaseSelection, ReleaseSelectionFile,
    ReleaseTask, SHA, _check_normalization, _eligible, _fail, _frozen, _identifier,
    _load_model, _target, _validate, evidence_input, recipe_family_mapping,
    selected_gold, verify_recipe_approval, verify_recipe_references,
)
from finlab.synth.records import AlignmentManifest, CaseResult, RenderManifest
from finlab.util import canonical_json, identity, load_json, source_fingerprint

if TYPE_CHECKING:
    from finlab.store import StoreSession
    from finlab.scale import ScaleCaseRecord

MAX_SHARDS = 20_000
MAX_SHARD_BYTES = 67_108_864
_SPLITS = ("train", "dev", "test")
_EXCLUDABLE = {"permission_blocked", "fixture_origin_blocked", "review_required",
               "template_review_required", "task_ineligible", "input_ineligible"}


class ShardPlan(ContractModel):
    release_version: Literal["scale-release-spec-v1"] = "scale-release-spec-v1"
    recipe_id: str = Field(min_length=1, max_length=80)
    purpose: ReleasePurpose
    task: ReleaseTask
    shard_size: int = Field(ge=1, le=1000, strict=True)
    approval_artifact_sha256: str = Field(pattern=SHA)
    max_shard_bytes: int = Field(default=16_777_216, ge=1024, le=MAX_SHARD_BYTES, strict=True)
    # This optional file is exact, immutable and capped at 1000 selections. It is
    # for a bounded reviewed recipe, not an unbounded list of all scale cases.
    reviewed_selection_artifact_id: str | None = Field(default=None, pattern=SHA)


class RegisteredRelease(ContractModel):
    registration_version: Literal["scale-release-registration-v1"] = "scale-release-registration-v1"
    release_id: str
    spec_artifact_id: str = Field(pattern=SHA)
    frozen_recipe_artifact_id: str = Field(pattern=SHA)
    family_mapping_sha256: str = Field(pattern=SHA)
    source_fingerprint: str
    variants: tuple[str, ...] = Field(default=(), max_length=4)
    total_count: int = Field(gt=0, le=10_000_000, strict=True)
    shard_count: int = Field(gt=0, le=MAX_SHARDS, strict=True)
    plan: ShardPlan



class ShardReceipt(ContractModel):
    shard_version: Literal["scale-release-shard-v1"] = "scale-release-shard-v1"
    release_id: str
    shard_index: int = Field(ge=0, lt=MAX_SHARDS, strict=True)
    registration_artifact_id: str = Field(pattern=SHA)
    spec_artifact_id: str = Field(pattern=SHA)
    frozen_recipe_artifact_id: str = Field(pattern=SHA)
    approval_artifact_sha256: str = Field(pattern=SHA)
    purpose: ReleasePurpose
    task: ReleaseTask
    start: int = Field(ge=0, strict=True)
    stop: int = Field(gt=0, strict=True)
    case_count: int = Field(gt=0, le=1000, strict=True)
    selected_count: int = Field(gt=0, le=5000, strict=True)
    eligible_count: int = Field(ge=0, le=5000, strict=True)
    excluded_count: int = Field(ge=0, le=5000, strict=True)
    split_counts: dict[Literal["train", "dev", "test"], int]
    exclusions: dict[str, int]
    coverage: dict[str, int]
    bytes: int = Field(ge=0, le=MAX_SHARD_BYTES, strict=True)
    files: dict[Literal["train", "dev", "test"], ArtifactRef]
    audit: ArtifactRef

def _named(session: StoreSession, namespace: str, name: str) -> ArtifactRef:
    ref = session.get_named(namespace, name)
    if ref is None:
        _fail("missing_artifact", "A required registered local artifact is missing.")
    assert ref is not None
    return ref


def load_scale_case(session: StoreSession, recipe_id: str, case_index: int) -> tuple[
    ArtifactRef, ScaleCaseRecord, CaseResult, FrozenSplitManifest
]:
    """Check lazy global membership against exact case, render and alignment refs."""
    from finlab.scale import ScaleCaseRecord, case_record_name, frozen_recipe
    from finlab.synth.recipe import case_at

    freeze_ref, frozen, recipe = frozen_recipe(session, recipe_id)
    if type(case_index) is not int or not 0 <= case_index < frozen.total_count:
        _fail("invalid_selection", "Case index is outside the frozen recipe.")
    expected = case_at(recipe, case_index)
    ref = _named(session, "scale_case", case_record_name(recipe_id, case_index))
    case = _load_model(session, ref.sha256, ScaleCaseRecord)
    keys = ("case_id", "family_id", "parent_id", "group_id", "split")
    if (case.recipe_id != recipe_id or case.case_index != case_index
            or case.frozen_recipe_artifact_id != freeze_ref.sha256
            or any(getattr(case, key) != getattr(expected, key) for key in keys)):
        _fail("split_conflict", "Scale case differs from the frozen global membership.")
    result = _validate(CaseResult, case.result)
    if (any(getattr(result, key) != getattr(expected, key) for key in keys)
            or any(getattr(result, key) != getattr(expected, key)
                   for key in ("product", "language", "currency"))):
        _fail("integrity_failure", "Scale result identity differs from its recipe case.")
    if (result.evidence_artifact_id is None or result.alignment_manifest_id is None
            or result.alignment_record_id is None):
        _fail("missing_artifact", "Canonical case evidence or alignment is unfinished.")
    split_ref, legacy = _frozen(session, case.split_manifest_id)
    if split_ref.sha256 != case.split_manifest_artifact_id:
        _fail("split_conflict", "Scale case legacy split reference differs.")
    render = _load_model(session, result.render_manifest_id, RenderManifest)
    if (render.split_manifest_id != legacy.manifest_id or render.spec_sha256 != legacy.spec_sha256
            or render.template_set_sha256 != frozen.template_set_sha256
            or render.asset_set_sha256 != frozen.asset_set_sha256
            or getattr(render, "variant_provenance", {})
            or render.source_id != recipe.source_id or render.generator_version != recipe.generator_version):
        _fail("integrity_failure", "Scale render differs from the frozen recipe or split.")
    family = next(f for f in recipe.families if f.family_id == case.family_id)
    expected_options = getattr(family, "template_options", {})
    if getattr(render, "family_options", {}).get(case.family_id, {}) != expected_options:
        _fail("integrity_failure", "Scale render options differ from its frozen recipe family.")
    layouts = getattr(render, "family_layouts", {})
    if layouts.get(case.family_id) != expected.layout:
        _fail("integrity_failure", "Scale render lacks the exact frozen family layout.")
    traces = [t for t in render.cases if t.case_id == case.case_id]
    if len(traces) != 1 or any(getattr(traces[0], k) != getattr(result, k) for k in (
            *keys, "document_id", "original_sha256", "truth_artifact_id", "product", "language", "currency")):
        _fail("integrity_failure", "Scale render trace differs from its registered result.")
    if traces[0].seed != expected.seed:
        _fail("integrity_failure", "Scale render seed differs from its recipe case.")
    alignment = _load_model(session, result.alignment_manifest_id, AlignmentManifest)
    if (any(getattr(alignment, k) != getattr(result, k) for k in (
            *keys, "document_id", "original_sha256", "truth_artifact_id", "evidence_artifact_id"))
            or alignment.render_manifest_id != result.render_manifest_id
            or alignment.record_artifact_id != result.alignment_record_id
            or alignment.currency_snapshot_artifact_id != frozen.currency_snapshot_artifact_id):
        _fail("integrity_failure", "Scale alignment provenance differs from its frozen case.")
    groups = [g for g in legacy.groups if g.group_id == case.group_id]
    if (len(groups) != 1 or groups[0].split != case.split
            or case.family_id not in groups[0].family_ids or case.parent_id not in groups[0].parent_ids):
        _fail("split_conflict", "Scale legacy split differs from global membership.")
    for sha in (result.original_sha256, result.truth_artifact_id, result.evidence_artifact_id,
                result.alignment_record_id):
        session.verify_object(sha)
    return ref, case, result, legacy



def load_scale_variant(session: StoreSession, recipe_id: str, case_index: int, preset: str) -> tuple[
    ArtifactRef, ScaleCaseRecord, CaseResult, FrozenSplitManifest
]:
    from finlab.scale import frozen_recipe
    from finlab.synth.variants import TRANSFORMS_VERSION

    ref, case, canonical, legacy = load_scale_case(session, recipe_id, case_index)
    _, frozen, recipe = frozen_recipe(session, recipe_id)
    variants = getattr(case, "variant_results", {})
    if set(variants) != set(recipe.variants) or preset not in recipe.variants:
        _fail("integrity_failure", "Variant receipts differ from declared frozen presets.")
    result = _validate(CaseResult, variants[preset])
    digest = identity({"recipe_id": recipe_id, "case_index": case_index, "preset": preset})
    seed = int(digest[:16], 16) & ((1 << 63) - 1)
    if (result.case_id != "v-" + digest[:56]
            or any(getattr(result, k) != getattr(canonical, k) for k in (
                "family_id", "parent_id", "group_id", "split", "truth_artifact_id",
                "product", "language", "currency"))
            or result.original_sha256 == canonical.original_sha256
            or result.document_id == canonical.document_id):
        _fail("split_conflict", "Variant identity or parent membership differs.")
    render = _load_model(session, result.render_manifest_id, RenderManifest)
    parent_render = _load_model(session, canonical.render_manifest_id, RenderManifest)
    provenance = getattr(render, "variant_provenance", {})
    if (provenance.get("parent_original_sha256") != canonical.original_sha256
            or provenance.get("preset") != preset or provenance.get("seed") != seed
            or provenance.get("transforms_version") != TRANSFORMS_VERSION
            or render.spec_sha256 != legacy.spec_sha256 or render.split_manifest_id != legacy.manifest_id
            or render.template_set_sha256 != frozen.template_set_sha256
            or render.asset_set_sha256 != frozen.asset_set_sha256
            or render.source_id != parent_render.source_id
            or render.generator_version != parent_render.generator_version
            or getattr(render, "family_layouts", {}) != getattr(parent_render, "family_layouts", {})
            or getattr(render, "family_options", {}) != getattr(parent_render, "family_options", {})):
        _fail("integrity_failure", "Variant render provenance differs from its canonical parent.")
    keys = ("case_id", "family_id", "parent_id", "group_id", "split", "document_id",
            "original_sha256", "truth_artifact_id", "product", "language", "currency")
    if (len(render.cases) != 1 or render.cases[0].seed != seed
            or any(getattr(render.cases[0], k) != getattr(result, k) for k in keys)):
        _fail("integrity_failure", "Variant render trace differs from its result.")
    if (result.evidence_artifact_id is None or result.alignment_manifest_id is None
            or result.alignment_record_id is None):
        _fail("missing_artifact", "Variant actual intake or alignment is unfinished.")
    alignment = _load_model(session, result.alignment_manifest_id, AlignmentManifest)
    if (any(getattr(alignment, k) != getattr(result, k) for k in (
            "case_id", "family_id", "parent_id", "group_id", "split", "document_id",
            "original_sha256", "truth_artifact_id", "evidence_artifact_id"))
            or alignment.render_manifest_id != result.render_manifest_id
            or alignment.record_artifact_id != result.alignment_record_id
            or alignment.currency_snapshot_artifact_id != frozen.currency_snapshot_artifact_id):
        _fail("integrity_failure", "Variant alignment differs from actual rendered/intake artifacts.")
    for sha in (result.original_sha256, result.evidence_artifact_id, result.alignment_record_id):
        session.verify_object(sha)
    return ref, case, result, legacy

def _registration(session: StoreSession, release_id: str) -> tuple[ArtifactRef, RegisteredRelease]:
    from finlab.scale import frozen_recipe

    _identifier(release_id)
    ref = _named(session, "scale_release", release_id)
    registration = _load_model(session, ref.sha256, RegisteredRelease)
    freeze_ref, frozen, recipe = frozen_recipe(session, registration.plan.recipe_id)
    if (registration.release_id != release_id or registration.frozen_recipe_artifact_id != freeze_ref.sha256
            or registration.variants != recipe.variants
            or registration.total_count != frozen.total_count
            or registration.family_mapping_sha256 != identity(recipe_family_mapping(recipe))
            or _load_model(session, registration.spec_artifact_id, ShardPlan) != registration.plan):
        _fail("integrity_failure", "Registered release differs from its immutable inputs.")
    if registration.source_fingerprint != source_fingerprint():
        _fail("release_conflict", "Release source code changed; register a new release ID.")
    return ref, registration


def register_release(session: StoreSession, path: Path, *, release_id: str | None = None) -> dict[str, Any]:
    from finlab.scale import frozen_recipe

    plan = _validate(ShardPlan, load_json(path, max_bytes=MAX_SELECTION_BYTES))
    freeze_ref, frozen, recipe = frozen_recipe(session, plan.recipe_id)
    shard_count = (frozen.total_count + plan.shard_size - 1) // plan.shard_size
    if shard_count > MAX_SHARDS:
        _fail("release_size_limit", "Increase shard size to fit the bounded shard count.")
    if plan.max_shard_bytes > session.config.limits.max_worker_output_bytes:
        _fail("release_size_limit", "Shard byte limit exceeds configured publication limits.")
    # Identical declared layouts cannot be treated as independent split families.
    layout_splits: dict[str, str] = {}
    for family in recipe.families:
        if layout_splits.setdefault(family.layout, family.split) != family.split:
            _fail("split_conflict", "Correlated declared layouts cross frozen splits.")
    if plan.purpose != "fixture_test" and plan.reviewed_selection_artifact_id is None:
        _fail("review_required", "Nonfixture releases require exact human-reviewed selections.")
    if plan.reviewed_selection_artifact_id is not None:
        selections = _load_model(session, plan.reviewed_selection_artifact_id, ReleaseSelectionFile).selections
        if frozen.total_count * (1 + len(recipe.variants)) > len(selections) or len({s.document_id for s in selections}) != len(selections):
            _fail("invalid_selection", "Reviewed selections must cover the bounded canonical recipe exactly.")
        if len(selections) != frozen.total_count * (1 + len(recipe.variants)):
            _fail("invalid_selection", "Reviewed selection count differs from the frozen recipe.")
    spec_ref = session.publish_bytes(canonical_json(plan), "application/json")
    key = identity({"spec": spec_ref.sha256, "freeze": freeze_ref.sha256})
    release_id = release_id or key
    _identifier(release_id)
    existing = session.get_named("scale_release", release_id)
    if existing is not None:
        _, old = _registration(session, release_id)
        if old.spec_artifact_id != spec_ref.sha256:
            _fail("release_conflict", "Release ID already selects another spec.")
        return _registration_summary(existing, old)
    registration = RegisteredRelease(release_id=release_id, spec_artifact_id=spec_ref.sha256,
        frozen_recipe_artifact_id=freeze_ref.sha256,
        family_mapping_sha256=identity(recipe_family_mapping(recipe)), source_fingerprint=source_fingerprint(), variants=recipe.variants,
        total_count=frozen.total_count, shard_count=shard_count, plan=plan)
    ref = session.publish_bytes(canonical_json(registration), "application/json")
    session.put_named("scale_release", release_id, ref)
    return _registration_summary(ref, registration)


def _registration_summary(ref: ArtifactRef, registered: RegisteredRelease) -> dict[str, Any]:
    return {"release_id": registered.release_id, "registration_artifact_id": ref.sha256,
            "spec_artifact_id": registered.spec_artifact_id, "artifact_sha256": registered.spec_artifact_id, "total_count": registered.total_count,
            "shard_count": registered.shard_count, "status": "completed"}


def _approval(session: StoreSession, registration: RegisteredRelease, sha: str) -> None:
    if sha != registration.plan.approval_artifact_sha256:
        _fail("template_review_required", "Approval signal differs from the registered spec.")
    verify_recipe_approval(session, registration.plan.recipe_id, sha)
    from finlab.scale import frozen_recipe
    _, _, recipe = frozen_recipe(session, registration.plan.recipe_id)
    verify_recipe_references(session, recipe, purpose=registration.plan.purpose)


def _shard_name(release_id: str, index: int, spec_sha: str, approval_sha: str) -> str:
    return identity({"release_id": release_id, "shard_index": index,
                     "spec_artifact_id": spec_sha, "approval_artifact_sha256": approval_sha})


def _summary(receipt: dict[str, Any], sha: str) -> dict[str, Any]:
    return {"release_id": receipt["release_id"], "shard_index": receipt["shard_index"],
            "shard_manifest_artifact_id": sha, "selected_count": receipt["selected_count"],
            "eligible_count": receipt["eligible_count"], "excluded_count": receipt["excluded_count"],
            "status": "completed"}


def _check_receipt(session: StoreSession, registration_ref: ArtifactRef, registration: RegisteredRelease,
                   index: int, sha: str) -> dict[str, Any]:
    receipt = _load_model(session, sha, ShardReceipt).model_dump(mode="json")
    start = index * registration.plan.shard_size
    stop = min(start + registration.plan.shard_size, registration.total_count)
    if (receipt.get("shard_version") != "scale-release-shard-v1"
            or receipt.get("registration_artifact_id") != registration_ref.sha256
            or receipt.get("spec_artifact_id") != registration.spec_artifact_id
            or receipt.get("frozen_recipe_artifact_id") != registration.frozen_recipe_artifact_id
            or receipt.get("approval_artifact_sha256") != registration.plan.approval_artifact_sha256
            or receipt.get("purpose") != registration.plan.purpose or receipt.get("task") != registration.plan.task
            or receipt.get("release_id") != registration.release_id or receipt.get("shard_index") != index
            or receipt.get("start") != start or receipt.get("stop") != stop
            or receipt.get("case_count") != stop - start
            or receipt.get("selected_count") != (stop - start) * (1 + len(registration.variants))
            or receipt.get("eligible_count", -1) + receipt.get("excluded_count", -1) != (stop - start) * (1 + len(registration.variants))):
        _fail("integrity_failure", "Shard receipt differs from its registered window.")
    if (set(receipt["files"]) != set(_SPLITS)
            or sum(receipt["split_counts"].values()) != receipt["eligible_count"]
            or sum(receipt["exclusions"].values()) != receipt["excluded_count"]
            or any(type(v) is not int or v < 0 for counters in (
                receipt["split_counts"], receipt["exclusions"], receipt["coverage"]) for v in counters.values())
            or sum(r["size_bytes"] for r in receipt["files"].values()) != receipt["bytes"]
            or receipt["bytes"] > registration.plan.max_shard_bytes
            or receipt["audit"]["size_bytes"] > registration.plan.max_shard_bytes):
        _fail("integrity_failure", "Shard counts, split files or byte bounds differ.")
    for ref in [*receipt["files"].values(), receipt["audit"]]:
        verified = session.verify_object(ref["sha256"])
        if verified.model_dump(mode="json") != ref:
            _fail("integrity_failure", "Shard object metadata differs.")
    return receipt


def release_shard(session: StoreSession, release_id: str, shard_index: int,
                  approval_artifact_sha256: str, *, artifact_sha256: str) -> dict[str, Any]:
    registration_ref, registration = _registration(session, release_id)
    if artifact_sha256 != registration.spec_artifact_id:
        _fail("release_conflict", "Selected release spec artifact differs from registration.")
    if type(shard_index) is not int or not 0 <= shard_index < registration.shard_count:
        _fail("invalid_selection", "Shard index is outside the registered release.")
    _approval(session, registration, approval_artifact_sha256)
    name = _shard_name(release_id, shard_index, artifact_sha256, approval_artifact_sha256)
    existing = session.get_named("scale_release_shard", name)
    if existing is not None:
        receipt = _check_receipt(session, registration_ref, registration, shard_index, existing.sha256)
        if not _recheck_shard_gates(session, registration, receipt):
            return {"release_id": release_id, "shard_index": shard_index, "status": "blocked"}
        return _summary(receipt, existing.sha256)
    plan = registration.plan
    reviewed = {}
    if plan.reviewed_selection_artifact_id is not None:
        reviewed = {s.document_id: s for s in _load_model(
            session, plan.reviewed_selection_artifact_id, ReleaseSelectionFile).selections}
    start = shard_index * plan.shard_size
    stop = min(start + plan.shard_size, registration.total_count)
    coverage: Counter[str] = Counter()
    split_counts: Counter[str] = Counter()
    exclusions: Counter[str] = Counter()
    claims: list[tuple[str, dict[str, Any]]] = []
    bytes_written = 0
    # The coordinator owns this session and its OS lock. This is local trusted
    # staging, never the system temporary directory or a worker-selected path.
    session.guard(write=True)
    with TemporaryDirectory(prefix="release-", dir=session.config.storage.root / "staging") as directory:
        paths = {split: Path(directory) / (split + ".jsonl") for split in _SPLITS}
        audit_path = Path(directory) / "audit.jsonl"
        with ExitStack() as stack:
            streams = {split: stack.enter_context(path.open("wb")) for split, path in paths.items()}
            audit = stack.enter_context(audit_path.open("wb"))
            audit_bytes = 0
            for index in range(start, stop):
                session.check_cancelled()
                case_ref, case, canonical, legacy = load_scale_case(session, plan.recipe_id, index)
                results = [(None, canonical)]
                results.extend((preset, load_scale_variant(session, plan.recipe_id, index, preset)[2])
                               for preset in registration.variants)
                for preset, result in results:
                    session.check_cancelled()
                    selection = reviewed.get(result.document_id)
                    if selection is None and reviewed:
                        _fail("invalid_selection", "An exact reviewed case selection is missing.")
                    if selection is None:
                        selection = ReleaseSelection(document_id=result.document_id,
                            evidence_artifact_id=result.evidence_artifact_id,
                            record_artifact_id=result.alignment_record_id,
                            alignment_manifest_artifact_id=result.alignment_manifest_id, group_id=case.group_id)
                    if plan.purpose != "fixture_test" and selection.review_revision_artifact_id is None:
                        _fail("review_required", "Nonfixture selection lacks a human review revision.")
                    coverage["selected:" + (preset or "canonical")] += 1
                    from finlab.evaluate import release_record_coverage
                    source_record = _load_model(session, result.alignment_record_id, StatementRecord)
                    source_evidence = _load_model(session, result.evidence_artifact_id, EvidenceDocument)
                    metrics = release_record_coverage(source_record, source_evidence, task=plan.task)
                    coverage.update({"selected_" + k: v for k, v in metrics.items()})
                    coverage.update({"preset:" + (preset or "canonical") + ":" + k: v for k, v in metrics.items()})
                    coverage["selected_backend:" + source_evidence.backend] += 1
                    entry = {"case_index": index, "case_record_artifact_id": case_ref.sha256,
                             "selection": selection.model_dump(mode="json"), "split": case.split, "preset": preset}
                    claim_name = identity({"release_id": release_id, "original": result.original_sha256})
                    claim = {"release_id": release_id, "original_sha256": result.original_sha256,
                             "case_index": index, "preset": preset, "group_id": case.group_id, "split": case.split}
                    old = session.get_named("scale_release_original", claim_name)
                    if old is not None and session.read_json(old.sha256) != claim:
                        _fail("split_conflict", "An original is duplicated or crosses release groups.")
                    if any(n == claim_name for n, _ in claims):
                        _fail("split_conflict", "An original is duplicated inside the shard.")
                    claims.append((claim_name, claim))
                    try:
                        record, evidence, provenance = selected_gold(session, selection, legacy,
                            purpose=plan.purpose, global_template_approval=(plan.recipe_id, index, approval_artifact_sha256, preset))
                        _eligible(record, evidence, selection.evidence_artifact_id, plan.task)
                        if plan.task == "normalization":
                            provenance.update(_check_normalization(session, record, provenance))
                        example = {"example_version": "release-example-v1", "example_id": identity(selection),
                            "input": evidence_input(evidence, selection.evidence_artifact_id, plan.task),
                            "target": _target(record, plan.task, evidence, selection.evidence_artifact_id)}
                        payload = canonical_json(example) + b"\n"
                        if bytes_written + len(payload) > plan.max_shard_bytes:
                            _fail("release_size_limit", "Shard exceeds its byte bound; no receipt was published.")
                        bytes_written += len(payload)
                        streams[case.split].write(payload)
                        split_counts[case.split] += 1
                        coverage["included:" + (preset or "canonical")] += 1
                        coverage["backend:" + evidence.backend] += 1
                        coverage["included_rows"] += sum(len(a.rows) for a in record.accounts)
                        entry.update({"status": "included", "provenance": provenance,
                                      "example_sha256": identity(example)})
                    except FinlabError as exc:
                        if exc.code not in _EXCLUDABLE:
                            raise
                        exclusions[exc.code] += 1
                        entry.update({"status": "excluded", "reason": exc.code})
                    audit_payload = canonical_json(entry) + b"\n"
                    audit_bytes += len(audit_payload)
                    if len(audit_payload) > MAX_SELECTION_BYTES or audit_bytes > plan.max_shard_bytes:
                        _fail("release_size_limit", "Shard provenance exceeds its byte bound.")
                    audit.write(audit_payload)
        files = {split: session.publish_file(path, "application/x-ndjson", max_bytes=plan.max_shard_bytes)
                 for split, path in paths.items()}
        audit_ref = session.publish_file(audit_path, "application/x-ndjson", max_bytes=plan.max_shard_bytes)
    for claim_name, claim in claims:
        session.check_cancelled()
        ref = session.publish_bytes(canonical_json(claim), "application/json")
        session.put_named("scale_release_original", claim_name, ref)
    receipt = {"shard_version": "scale-release-shard-v1", "release_id": release_id,
        "shard_index": shard_index, "registration_artifact_id": registration_ref.sha256,
        "spec_artifact_id": registration.spec_artifact_id,
        "frozen_recipe_artifact_id": registration.frozen_recipe_artifact_id,
        "approval_artifact_sha256": approval_artifact_sha256,
        "purpose": plan.purpose, "task": plan.task, "start": start, "stop": stop,
        "case_count": stop - start, "selected_count": (stop - start) * (1 + len(registration.variants)), "eligible_count": sum(split_counts.values()),
        "excluded_count": sum(exclusions.values()), "split_counts": dict(split_counts),
        "exclusions": dict(exclusions), "coverage": dict(coverage), "bytes": bytes_written,
        "files": {split: ref.model_dump(mode="json") for split, ref in files.items()},
        "audit": audit_ref.model_dump(mode="json")}
    ref = session.publish_bytes(canonical_json(_validate(ShardReceipt, receipt)), "application/json")
    session.put_named("scale_release_shard", name, ref)
    return _summary(receipt, ref.sha256)


def finalize_release(session: StoreSession, release_id: str,
                     approval_artifact_sha256: str, *, artifact_sha256: str) -> dict[str, Any]:
    registration_ref, registration = _registration(session, release_id)
    if artifact_sha256 != registration.spec_artifact_id:
        _fail("release_conflict", "Selected release spec artifact differs from registration.")
    _approval(session, registration, approval_artifact_sha256)
    # Missing receipts block finalization. Windows are disjoint by the frozen
    # plan; original claims enforce duplicate/group consistency across retries.
    totals: Counter[str] = Counter()
    split_counts: Counter[str] = Counter()
    coverage: Counter[str] = Counter()
    exclusions: Counter[str] = Counter()
    session.guard(write=True)
    with TemporaryDirectory(prefix="release-index-", dir=session.config.storage.root / "staging") as directory:
        index_paths = {split: Path(directory) / (split + "-index.jsonl") for split in _SPLITS}
        with ExitStack() as stack:
            indexes = {split: stack.enter_context(path.open("wb")) for split, path in index_paths.items()}
            index_bytes: Counter[str] = Counter()
            for index in range(registration.shard_count):
                session.check_cancelled()
                ref = session.get_named("scale_release_shard", _shard_name(release_id, index, artifact_sha256, approval_artifact_sha256))
                if ref is None:
                    return {"release_id": release_id, "status": "blocked", "missing_shard_index": index,
                            "completed_shard_count": index, "shard_count": registration.shard_count}
                receipt = _check_receipt(session, registration_ref, registration, index, ref.sha256)
                if not _recheck_shard_gates(session, registration, receipt):
                    return {"release_id": release_id, "status": "blocked", "blocked_shard_index": index,
                            "shard_count": registration.shard_count}
                for key in ("case_count", "selected_count", "eligible_count", "excluded_count"):
                    totals[key] += receipt[key]
                coverage.update(receipt["coverage"])
                exclusions.update(receipt["exclusions"])
                split_counts.update(receipt["split_counts"])
                for split in _SPLITS:
                    entry = {"shard_index": index, "shard_manifest_artifact_id": ref.sha256,
                             "file": receipt["files"][split], "count": receipt["split_counts"].get(split, 0)}
                    payload = canonical_json(entry) + b"\n"
                    index_bytes[split] += len(payload)
                    if index_bytes[split] > min(MAX_SHARD_BYTES, session.config.limits.max_worker_output_bytes):
                        _fail("release_size_limit", "Final shard index exceeds the byte bound.")
                    indexes[split].write(payload)
        if totals["case_count"] != registration.total_count:
            _fail("integrity_failure", "Completed shard windows do not cover the registered recipe.")
        if not totals["eligible_count"]:
            return {"release_id": release_id, "status": "blocked", "eligible_count": 0,
                    "excluded_count": totals["excluded_count"], "shard_count": registration.shard_count}
        refs = {split: session.publish_file(path, "application/x-ndjson", max_bytes=min(MAX_SHARD_BYTES, session.config.limits.max_worker_output_bytes))
                for split, path in index_paths.items()}
    label = ("FIXTURE_ONLY_NOT_TRAINING_READY" if registration.plan.purpose == "fixture_test" else
             "PRIVATE_BENCHMARK_ONLY" if registration.plan.purpose == "private_benchmark" else
             "PERMISSIONED_HUMAN_REVIEWED")
    manifest = {"release_version": "scale-dataset-manifest-v1", "release_id": release_id,
        "registration_artifact_id": registration_ref.sha256, "spec_artifact_id": registration.spec_artifact_id,
        "frozen_recipe_artifact_id": registration.frozen_recipe_artifact_id,
        "family_mapping_sha256": registration.family_mapping_sha256,
        "approval_artifact_sha256": approval_artifact_sha256,
        "reviewed_selection_artifact_id": registration.plan.reviewed_selection_artifact_id,
        "source_fingerprint": registration.source_fingerprint,
        "purpose": registration.plan.purpose, "task": registration.plan.task, "label": label,
        "shard_count": registration.shard_count, **dict(totals), "split_counts": dict(split_counts),
        "coverage": dict(coverage), "exclusions": dict(exclusions),
        "split_indexes": {split: ref.model_dump(mode="json") for split, ref in refs.items()},
        "known_gaps": ["Operator declarations do not prove human attention.",
                       "Declared scans use actual intake; a failed variant blocks its whole case.",
                       "Synthetic coverage does not establish real-bank performance.",
                       "Excluded cases and unresolved row counts remain in source coverage."]}
    ref = session.publish_bytes(canonical_json(manifest), "application/json")
    session.put_named("scale_dataset", release_id, ref)
    return {"release_id": release_id, "manifest_artifact_id": ref.sha256,
            "shard_count": registration.shard_count, **dict(totals), "status": "completed"}


def _recheck_shard_gates(
    session: StoreSession, registration: RegisteredRelease, receipt: dict[str, Any],
) -> bool:
    """Recheck current permissions/review/evidence before completed publication.

    Audit lines are bounded separately from the shard; scan them one at a time.
    An excluded entry stays excluded. Changed gates block finalization rather
    than silently changing an already immutable shard's selection.
    """
    from finlab.platforms.filesystem import decode_json

    plan = registration.plan
    audit_ref = session.verify_object(receipt["audit"]["sha256"])
    if audit_ref.size_bytes > plan.max_shard_bytes:
        _fail("release_size_limit", "Shard audit exceeds the bound.")
    with session.object_path(audit_ref.sha256).open("rb") as stream:
        for index in range(receipt["start"], receipt["stop"]):
            session.check_cancelled()
            for preset in (None, *registration.variants):
                session.check_cancelled()
                line = stream.readline(MAX_SELECTION_BYTES + 1)
                if not line or len(line) > MAX_SELECTION_BYTES or not line.endswith(b"\n"):
                    _fail("integrity_failure", "Shard audit line is missing or oversized.")
                entry = decode_json(line)
                if (not isinstance(entry, dict) or entry.get("case_index") != index
                        or entry.get("preset") != preset or entry.get("status") not in ("included", "excluded")):
                    _fail("integrity_failure", "Shard audit differs from its exact case window.")
                case_ref, case, result, legacy = (load_scale_case(session, plan.recipe_id, index) if preset is None
                    else load_scale_variant(session, plan.recipe_id, index, preset))
                selection = _validate(ReleaseSelection, entry.get("selection"))
                if (entry.get("case_record_artifact_id") != case_ref.sha256 or entry.get("split") != case.split
                        or selection.document_id != result.document_id
                        or selection.evidence_artifact_id != result.evidence_artifact_id
                        or selection.group_id != case.group_id):
                    _fail("integrity_failure", "Shard audit selection differs from registered actual evidence.")
                claim_name = identity({"release_id": registration.release_id, "original": result.original_sha256})
                expected_claim = {"release_id": registration.release_id, "original_sha256": result.original_sha256,
                    "case_index": index, "preset": preset, "group_id": case.group_id, "split": case.split}
                claim_ref = _named(session, "scale_release_original", claim_name)
                if session.read_json(claim_ref.sha256) != expected_claim:
                    _fail("split_conflict", "Shard original claim differs from frozen membership.")
                if entry["status"] == "excluded":
                    continue
                try:
                    record, evidence, provenance = selected_gold(session, selection, legacy, purpose=plan.purpose,
                        global_template_approval=(plan.recipe_id, index, plan.approval_artifact_sha256, preset))
                    _eligible(record, evidence, selection.evidence_artifact_id, plan.task)
                    if plan.task == "normalization":
                        provenance.update(_check_normalization(session, record, provenance))
                    example = {"example_version": "release-example-v1", "example_id": identity(selection),
                        "input": evidence_input(evidence, selection.evidence_artifact_id, plan.task),
                        "target": _target(record, plan.task, evidence, selection.evidence_artifact_id)}
                    if entry.get("example_sha256") != identity(example):
                        _fail("integrity_failure", "Shard example differs from exact supported targets.")
                except FinlabError as exc:
                    if exc.code not in _EXCLUDABLE:
                        raise
                    return False
        if stream.read(1):
            _fail("integrity_failure", "Shard audit has unexpected extra selections.")
    return True
