"""Compact recipe registration and one-case execution through existing evidence code.

The catalog owns the immutable recipe, snapshot and template dependencies. Temporal
receives only opaque IDs and small summaries. Case truth, PDFs and extracted values
stay in local objects. A recipe's family grouping is frozen before augmentation;
each case also has a small legacy split manifest for the existing pilot APIs.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
import re
from typing import TYPE_CHECKING, Any, Literal

from pydantic import Field

from finlab.contracts import ContractModel
from finlab.errors import FinlabError
from finlab.util import canonical_json, identity

if TYPE_CHECKING:
    from finlab.store import StoreSession
    from finlab.synth.recipe import DatasetRecipe

_SHA = r"^[0-9a-f]{64}$"
_ID = r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$"
_JSON = "application/json"


class FrozenRecipe(ContractModel):
    freeze_version: Literal["scale-recipe-freeze-v1"] = "scale-recipe-freeze-v1"
    recipe_id: str = Field(pattern=_ID)
    recipe_artifact_id: str = Field(pattern=_SHA)
    recipe_sha256: str = Field(pattern=_SHA)
    currency_snapshot_artifact_id: str = Field(pattern=_SHA)
    wording_artifact_id: str | None = Field(default=None, pattern=_SHA)
    template_set_sha256: str = Field(pattern=_SHA)
    asset_set_sha256: str = Field(pattern=_SHA)
    total_count: int = Field(gt=0, le=10_000_000, strict=True)


class ScaleCaseRecord(ContractModel):
    case_version: Literal["scale-case-v1"] = "scale-case-v1"
    recipe_id: str = Field(pattern=_ID)
    frozen_recipe_artifact_id: str = Field(pattern=_SHA)
    case_index: int = Field(ge=0, strict=True)
    case_id: str
    family_id: str
    parent_id: str
    group_id: str
    split: Literal["train", "dev", "test"]
    split_manifest_id: str
    split_manifest_artifact_id: str = Field(pattern=_SHA)
    result: dict[str, Any]
    variant_results: dict[str, dict[str, Any]] = Field(default_factory=dict, max_length=4)


def _named(session: StoreSession, namespace: str, name: str) -> Any:
    ref = session.get_named(namespace, name)
    if ref is None:
        raise FinlabError("missing_artifact", "Required registered local artifact is missing.", exit_code=2)
    session.verify_object(ref.sha256)
    return ref


def register_recipe(session: StoreSession, path: Path, *, recipe_id: str | None = None) -> dict:
    """Register a compact local recipe; registration does not freeze or execute it."""
    from finlab.synth.recipe import load_recipe, recipe_identity, total_cases

    recipe = load_recipe(path)
    sha = recipe_identity(recipe)
    recipe_id = recipe_id or sha
    # Reuse the strict frozen-contract ID boundary without accessing any files.
    if not re.fullmatch(_ID, recipe_id):
        raise FinlabError("invalid_recipe", "Recipe identity is invalid.", exit_code=2)
    ref = session.publish_bytes(canonical_json(recipe), _JSON)
    session.put_named("recipe_inputs", recipe_id, ref)
    return {"recipe_id": recipe_id, "artifact_sha256": ref.sha256,
            "total_count": total_cases(recipe), "status": "ready"}


def recipe_definition(session: StoreSession, recipe_id: str) -> DatasetRecipe:
    from finlab.synth.recipe import load_recipe

    ref = _named(session, "recipe_inputs", recipe_id)
    return load_recipe(session.object_path(ref.sha256))


def register_profile_recipe(session: StoreSession, path: Path, approval_artifact_id: str,
                            *, recipe_id: str | None = None) -> dict:
    """Attach one approved reference to a recipe using numeric layout presets.

    Only actual horizontal margins are snapped. Font size and row density are
    not inferred from counts or OCR text. All other family options remain explicit.
    This utility registers a new immutable definition and never freezes/generates.
    """
    from statistics import median
    from finlab.formats.models import FormatApproval, FormatProfile
    from finlab.formats.registry import validate_approval
    from finlab.synth.layouts import template_options_from_profile
    from finlab.synth.recipe import DatasetRecipe, load_recipe, recipe_identity, total_cases

    approval = FormatApproval.model_validate(session.read_json(approval_artifact_id))
    validate_approval(session, approval_artifact_id, document_id=approval.document_id,
                     profile_artifact_id=approval.profile_artifact_id)
    profile = FormatProfile.model_validate(session.read_json(approval.profile_artifact_id))
    recipe = load_recipe(path)
    matching = [f for f in recipe.families if f.family_id == approval.template_family_id]
    if len(matching) != 1 or matching[0].layout != approval.template_layout or matching[0].group_id != approval.group_id:
        raise FinlabError("profile_recipe_mismatch", "Recipe family, layout and group must match the approved reference.")
    margins = [min(p.content_bbox[0], p.width - p.content_bbox[2])
               for p in profile.pages if p.content_bbox is not None]
    geometry = {"margin_x_pt": median(margins)} if margins else {}
    options = template_options_from_profile(geometry).as_dict()
    options.update(matching[0].template_options)
    body = recipe.model_dump(mode="json")
    for family in body["families"]:
        if family["family_id"] == approval.template_family_id:
            family.update(template_options=options, profile_approval_artifact_id=approval_artifact_id)
    recipe = DatasetRecipe.model_validate(body)
    recipe_id = recipe_id or recipe_identity(recipe)
    if not re.fullmatch(_ID, recipe_id):
        raise FinlabError("invalid_recipe", "Recipe identity is invalid.", exit_code=2)
    ref = session.publish_bytes(canonical_json(recipe), _JSON)
    session.put_named("recipe_inputs", recipe_id, ref)
    return {"recipe_id": recipe_id, "artifact_sha256": ref.sha256,
            "total_count": total_cases(recipe), "status": "ready"}


def freeze_recipe(session: StoreSession, recipe_id: str) -> dict:
    """Pin the snapshot, trusted templates and compact global split declarations."""
    from finlab.normalize import load_currency_snapshot
    from finlab.synth import assets, layouts
    from finlab.synth.recipe import recipe_identity, total_cases

    recipe_ref = _named(session, "recipe_inputs", recipe_id)
    recipe = recipe_definition(session, recipe_id)
    source = session.config.source(recipe.source_id)
    if source.kind != "synthetic":
        raise FinlabError("synthetic_source_required", "Recipe source must be configured as synthetic.", exit_code=2)
    existing = session.get_named("frozen_recipe", recipe_id)
    if existing is not None:
        frozen = FrozenRecipe.model_validate(session.read_json(existing.sha256))
        if frozen.recipe_artifact_id != recipe_ref.sha256:
            raise FinlabError("recipe_conflict", "Recipe identity already selects another definition.")
        return {"recipe_id": recipe_id, "artifact_sha256": existing.sha256,
                "total_count": frozen.total_count, "status": "completed"}
    snapshot = session.publish_file(session.config.normalization.currency_snapshot, _JSON,
                                    max_bytes=1_048_576)
    metadata = load_currency_snapshot(session.object_path(snapshot.sha256))
    if metadata["snapshot_id"] != recipe.snapshot_id:
        raise FinlabError("snapshot_mismatch", "Recipe currency snapshot identity differs.", exit_code=2)
    for family in recipe.families:
        layouts.layout_for(family.family_id, layout_name=family.layout)
        layouts.template_options_from(family.template_options)
    from finlab.release import verify_recipe_references
    verify_recipe_references(session, recipe, purpose="fixture_test")
    assets.verify_assets()
    if recipe.wording_id is not None:
        wording_ref = _named(session, "wording", recipe.wording_id)
        from finlab.synth.wording import load_wording_pool
        if wording_ref.sha256 != recipe.wording_id or load_wording_pool(session.object_path(wording_ref.sha256)).wording_id != recipe.wording_id:
            raise FinlabError("wording_mismatch", "Recipe wording must select the exact registered accepted artifact.")
    frozen = FrozenRecipe(recipe_id=recipe_id, recipe_artifact_id=recipe_ref.sha256,
        recipe_sha256=recipe_identity(recipe), currency_snapshot_artifact_id=snapshot.sha256,
        wording_artifact_id=recipe.wording_id, template_set_sha256=assets.template_set_sha256(),
        asset_set_sha256=assets.asset_set_sha256(), total_count=total_cases(recipe))
    ref = session.publish_bytes(canonical_json(frozen), _JSON)
    session.put_named("frozen_recipe", recipe_id, ref)
    return {"recipe_id": recipe_id, "artifact_sha256": ref.sha256,
            "total_count": frozen.total_count, "status": "completed"}


def frozen_recipe(session: StoreSession, recipe_id: str) -> tuple[Any, FrozenRecipe, DatasetRecipe]:
    from finlab.synth.recipe import load_recipe, recipe_identity, total_cases

    ref = _named(session, "frozen_recipe", recipe_id)
    frozen = FrozenRecipe.model_validate(session.read_json(ref.sha256))
    if frozen.recipe_id != recipe_id:
        raise FinlabError("integrity_failure", "Frozen recipe identity differs.")
    recipe = load_recipe(session.object_path(frozen.recipe_artifact_id))
    if recipe_identity(recipe) != frozen.recipe_sha256 or total_cases(recipe) != frozen.total_count:
        raise FinlabError("integrity_failure", "Frozen recipe content differs.")
    session.verify_object(frozen.currency_snapshot_artifact_id)
    return ref, frozen, recipe


def recipe_window(session: StoreSession, recipe_id: str, start: int, limit: int) -> dict:
    """Return at most 64 indices, with no truth or unbounded case list."""
    _, frozen, _ = frozen_recipe(session, recipe_id)
    if type(start) is not int or type(limit) is not int or start < 0 or not 1 <= limit <= 64:
        raise FinlabError("invalid_recipe_range", "Recipe window is invalid.", exit_code=2)
    if start > frozen.total_count:
        raise FinlabError("invalid_recipe_range", "Recipe cursor exceeds its case count.", exit_code=2)
    stop = min(frozen.total_count, start + limit)
    return {"case_indices": list(range(start, stop)), "next_start": stop,
            "total_count": frozen.total_count}


def case_record_name(recipe_id: str, case_index: int) -> str:
    return identity({"recipe_id": recipe_id, "case_index": case_index})


def generate_case(session: StoreSession, recipe_id: str, case_index: int) -> dict:
    """Generate/publish one case and actual-document alignment, with retry receipts."""
    from finlab.normalize import load_currency_snapshot
    from finlab.release import freeze_synthetic_splits
    from finlab.synth import assets
    from finlab.synth.recipe import case_at
    from finlab.synth.scenarios import generate_scenario
    from finlab.synth.service import generate_synthetic
    from finlab.synth.spec import SynthCase, SynthFamily, SynthSpec

    freeze_ref, frozen, recipe = frozen_recipe(session, recipe_id)
    case = case_at(recipe, case_index)
    family = next(f for f in recipe.families if f.family_id == case.family_id)
    from finlab.release import verify_recipe_references
    verify_recipe_references(session, recipe, purpose="fixture_test")
    name = case_record_name(recipe_id, case_index)
    cached = session.get_named("scale_case", name)
    if cached is not None:
        stored = ScaleCaseRecord.model_validate(session.read_json(cached.sha256))
        if stored.frozen_recipe_artifact_id != freeze_ref.sha256 or stored.case_id != case.case_id:
            raise FinlabError("integrity_failure", "Case receipt differs from its frozen input.")
        for result in (stored.result, *stored.variant_results.values()):
            for key in ("original_sha256", "truth_artifact_id", "render_manifest_id", "evidence_artifact_id",
                        "draft_artifact_id", "alignment_manifest_id", "alignment_record_id"):
                if result.get(key) is not None:
                    session.verify_object(result[key])
        return _case_summary(stored, cached.sha256)
    if (assets.template_set_sha256() != frozen.template_set_sha256
            or assets.asset_set_sha256() != frozen.asset_set_sha256):
        raise FinlabError("template_changed", "Frozen template or asset version has changed.", exit_code=2)
    snapshot = load_currency_snapshot(session.object_path(frozen.currency_snapshot_artifact_id))
    wording = None
    if frozen.wording_artifact_id is not None:
        from finlab.synth.wording import load_wording_pool
        wording = load_wording_pool(session.object_path(frozen.wording_artifact_id))
    truth = generate_scenario(case, currency_snapshot=snapshot, wording=wording)
    spec = SynthSpec(generator_version=recipe.generator_version,
        seed_namespace=recipe.seed_namespace, source_id=recipe.source_id,
        families=[SynthFamily(family_id=case.family_id, layout=case.layout,
                              group_id=case.group_id, split=case.split)],
        cases=[SynthCase(case_id=case.case_id, family_id=case.family_id,
                         parent_id=case.parent_id, product=case.product,
                         language=case.language, currency=case.currency)])
    split_id = "sc-" + name[:60]
    split_ref = freeze_synthetic_splits(session, spec, manifest_id=split_id)
    # Pin normalization to the frozen object for the complete render/intake/align
    # operation. This is coordinator-local configuration, never a mutable file.
    original_config = session.config
    normalization = original_config.normalization.model_copy(update={
        "currency_snapshot": session.object_path(frozen.currency_snapshot_artifact_id)})
    session.config = original_config.model_copy(update={"normalization": normalization})
    try:
        permission = None
        if recipe.wording_id is not None:
            from finlab.contracts import PermissionRecord
            # Accepted wording metadata is not a permission grant. Until a rights
            # attestation workflow exists, only local fixture access is granted.
            permission = PermissionRecord(permission_id="wording-" + frozen.recipe_sha256,
                origin="synthetic", access="permitted", training="unknown", redistribution="unknown",
                evidence=["accepted_local_wording_rights_unverified", recipe.wording_id])
        run = generate_synthetic(session, split_id, spec=spec,
                                 truth_overrides={case.case_id: truth},
                                 family_options={case.family_id: family.template_options},
                                 permission_override=permission)
        result = run.cases[0]
        if result.status in {"intake_failed", "alignment_failed"}:
            raise FinlabError("case_processing_failed", "Case processing did not produce aligned evidence.", exit_code=5)
        variants = _generate_variants(session, frozen, recipe, case, result)
    finally:
        session.config = original_config
    stored = ScaleCaseRecord(recipe_id=recipe_id, frozen_recipe_artifact_id=freeze_ref.sha256,
        case_index=case_index, case_id=case.case_id, family_id=case.family_id,
        parent_id=case.parent_id, group_id=case.group_id, split=case.split,
        split_manifest_id=split_id, split_manifest_artifact_id=split_ref.sha256,
        result=result.model_dump(mode="json"), variant_results=variants)
    ref = session.publish_bytes(canonical_json(stored), _JSON)
    session.put_named("scale_case", name, ref)
    return _case_summary(stored, ref.sha256)


def _generate_variants(session: StoreSession, frozen: FrozenRecipe, recipe: DatasetRecipe,
                       case: Any, result: Any) -> dict[str, dict[str, Any]]:
    """Render derivatives with the same truth and grouping, then intake each PDF.

    Variant originals have their own content-addressed retry receipts. Raster
    variants require explicitly configured OCR; no native text is copied from
    the parent into the derivative's evidence.
    """
    from finlab import batch
    from finlab.platforms.runtime import run_worker
    from finlab.synth.records import CaseTrace, RenderManifest
    from finlab.synth.service import _align_case
    from finlab.synth.variants import TRANSFORMS_VERSION
    from finlab.util import source_fingerprint
    from importlib.metadata import version
    from finlab.platforms.runtime import readiness

    if not recipe.variants:
        return {}
    if session.config.intake.ocr_backend != "docling":
        raise FinlabError("ocr_required", "Raster recipe variants require prefetched local OCR.", exit_code=2)
    parent_render = RenderManifest.model_validate(session.read_json(result.render_manifest_id))
    # Permissions inherit the existing fictional generator/asset basis. The
    # deterministic transform introduces no outside content or new asset licence.
    source = session.config.source(recipe.source_id)
    runtime = readiness(session)
    out: dict[str, dict[str, Any]] = {}
    for preset in recipe.variants:
        session.check_cancelled()
        token = identity({"recipe_id": frozen.recipe_id, "case_index": case.case_index, "preset": preset})
        variant_id = "v-" + token[:56]
        seed = int(token[:16], 16) & ((1 << 63) - 1)
        cache_key = identity({"stage": TRANSFORMS_VERSION, "recipe": frozen.recipe_sha256,
            "original": result.original_sha256, "preset": preset, "seed": seed,
            "source_fingerprint": source_fingerprint(),
            "backends": {name: version(name) for name in ("pypdfium2", "pillow")},
            "runtime_identity": runtime["runtime_identity"], "executor_policy": runtime["policy_fingerprint"],
            "limits": session.config.limits.model_dump(mode="json")})
        cached = session.get_named("scale_variant_original", cache_key)
        if cached is None:
            produced = run_worker(session, task="variant",
                inputs={"original": session.object_path(result.original_sha256)},
                options={"original_sha256": result.original_sha256, "preset": preset, "seed": seed})
            original = session.publish_file(produced["pdf"], "application/pdf",
                                            max_bytes=session.config.limits.max_pdf_bytes)
            cached = session.publish_bytes(canonical_json({"original_sha256": original.sha256,
                "cache_key": cache_key}), _JSON)
            session.put_named("scale_variant_original", cache_key, cached)
        else:
            cached_body = session.read_json(cached.sha256)
            if cached_body.get("cache_key") != cache_key:
                raise FinlabError("integrity_failure", "Variant cache identity differs.")
            original = session.verify_object(cached_body["original_sha256"])
        # Reuse the original's exact permission record, including restrictions.
        observations = session.observations(result.document_id)
        if not observations:
            raise FinlabError("integrity_failure", "Parent synthetic permission is missing.")
        permission = observations[0].permission.model_copy(update={
            "permission_id": "variant-" + original.sha256[:24],
            **{action: session.effective_permission(result.document_id, action)
               for action in ("access", "training", "redistribution")}})
        document_id = session.register_document(original, source, original.sha256[:32] + ".pdf",
                                                 permission, new_acquisition=False)
        trace = CaseTrace(case_id=variant_id, family_id=case.family_id, parent_id=case.parent_id,
            group_id=case.group_id, split=case.split, product=case.product, language=case.language,
            currency=case.currency, seed=seed, truth_artifact_id=result.truth_artifact_id,
            original_sha256=original.sha256, document_id=document_id)
        render = parent_render.model_copy(update={"cases": [trace], "variant_provenance": {
            "parent_original_sha256": result.original_sha256, "preset": preset,
            "seed": seed, "transforms_version": TRANSFORMS_VERSION}})
        render_ref = session.publish_bytes(canonical_json(render), _JSON)
        session.put_named("synth_render_manifest", parent_render.spec_sha256[:24] + "." + render_ref.sha256[:16], render_ref)
        aligned = _align_case(session, trace, render_ref, None, batch, layout_name=case.layout)
        if aligned.status in {"intake_failed", "alignment_failed"}:
            raise FinlabError("case_processing_failed", "Variant did not produce aligned evidence.", exit_code=5)
        out[preset] = aligned.model_dump(mode="json")
    return out


def _case_summary(stored: ScaleCaseRecord, sha: str) -> dict:
    result = stored.result
    summary = {"recipe_id": stored.recipe_id, "case_index": stored.case_index,
        "case_result_artifact_id": sha, "document_id": result["document_id"],
        "status": "completed"}
    for key in ("render_manifest_id", "evidence_artifact_id", "draft_artifact_id",
                "alignment_manifest_id", "alignment_record_id"):
        if result.get(key) is not None:
            summary[key] = result[key]
    return summary


def command_handlers() -> dict[str, Callable[[StoreSession, dict], dict]]:
    """Finite adapter map; handlers hydrate all domain content inside local storage."""
    from finlab.batch import process_document
    from finlab.formats import register_format
    from finlab.shards import finalize_release, release_shard

    def format_request(session: StoreSession, payload: dict) -> dict:
        document_id = payload["document_id"]
        if session.get_named("format-evidence", document_id) is None:
            stage = process_document(session, document_id)
            evidence = stage.artifacts.get("evidence")
            if stage.status not in {"succeeded", "partial"} or evidence is None:
                raise FinlabError("reference_evidence_required", "Reference intake did not produce usable evidence.", exit_code=5)
            session.put_named("format-evidence", document_id, evidence)
        proposed_sha = payload.get("profile_artifact_sha256")
        if proposed_sha is not None:
            profile = session.get_named("format-profiles", document_id)
            if profile is None or profile.sha256 != proposed_sha:
                raise FinlabError("request_conflict", "Selected format proposal differs from the registered subject.")
        domain_payload = {k: v for k, v in payload.items() if k != "profile_artifact_sha256"}
        out = register_format(session, domain_payload)
        if "profile_artifact_sha256" in out:
            out["profile_artifact_id"] = out.pop("profile_artifact_sha256")
        return {k: v for k, v in out.items() if k in {
            "document_id", "profile_artifact_id", "approval_artifact_sha256", "status"}}

    def document(session: StoreSession, payload: dict) -> dict:
        stage = process_document(session, payload["document_id"])
        out = {"document_id": payload["document_id"],
               "status": "completed" if stage.status in {"succeeded", "partial"} else "blocked"}
        for key, ref in stage.artifacts.items():
            if key in {"evidence", "draft"}:
                out[key + "_artifact_id"] = ref.sha256
        return out

    return {
        "format.register": format_request,
        "document.process": document,
        "recipe.freeze": lambda s, p: freeze_recipe(s, p["recipe_id"]),
        "recipe.window": lambda s, p: recipe_window(s, p["recipe_id"], p["start"], p["limit"]),
        "synth.case": lambda s, p: generate_case(s, p["recipe_id"], p["case_index"]),
        "release.shard": lambda s, p: release_shard(s, p["release_id"], p["shard_index"],
                                                    p["approval_artifact_sha256"], artifact_sha256=p["artifact_sha256"]),
        "release.finalize": lambda s, p: finalize_release(s, p["release_id"],
                                                          p["approval_artifact_sha256"], artifact_sha256=p["artifact_sha256"]),
    }
