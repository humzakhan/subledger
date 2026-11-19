"""Local dataset CLI. Heavy parsers/renderers load only inside bounded workers."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, is_dataclass
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any, Callable

import typer
from pydantic import ValidationError

from finlab.errors import FinlabError

if TYPE_CHECKING:
    from finlab.config import AppConfig

app = typer.Typer(
    help="Local financial PDF evidence, review, and fictional dataset tooling.",
    add_completion=False,
    no_args_is_help=False,
)
storage_app = typer.Typer(help="Inspect, initialize, bind, and recover local storage.")
source_app = typer.Typer(help="Configured local PDF sources; no network collector.")
runtime_app = typer.Typer(help="Read-only runtime setup inspection.")
review_app = typer.Typer(help="Blind local annotation and immutable review revisions.")
export_app = typer.Typer(help="Selected document JSON/CSV companions.")
dataset_app = typer.Typer(help="Frozen grouped splits and gated JSONL exports.")
synth_app = typer.Typer(help="Code-owned fictional truth and statement generation.")
pilot_app = typer.Typer(help="Finite fictional pilot; never a runtime test pass claim.")
temporal_app = typer.Typer(help="Local durable orchestration; IDs only in workflow history.")
format_app = typer.Typer(help="Local reference profiles and operator template grouping.")
app.add_typer(storage_app, name="storage")
app.add_typer(source_app, name="source")
app.add_typer(runtime_app, name="runtime")
app.add_typer(review_app, name="review")
app.add_typer(export_app, name="export")
app.add_typer(dataset_app, name="dataset")
app.add_typer(synth_app, name="synth")
app.add_typer(pilot_app, name="pilot")
app.add_typer(temporal_app, name="temporal")
app.add_typer(format_app, name="format")
from finlab.bench.cli import app as bench_app
from finlab.reading_bench.cli import app as reading_bench_app
app.add_typer(bench_app, name="bench")
app.add_typer(reading_bench_app, name="reading-bench")
from finlab.train.together import app as together_app
train_app = typer.Typer(help="Optional explicitly approved training integrations.")
train_app.add_typer(together_app, name="together")
app.add_typer(train_app, name="train")


@dataclass(frozen=True)
class CliContext:
    config_path: Path | None

    def load(self) -> AppConfig:
        from finlab.config import load_config

        if self.config_path is None:
            raise FinlabError("config_required", "Supply --config before the command.", exit_code=2)
        return load_config(self.config_path)


def _config(ctx: typer.Context) -> AppConfig:
    state = ctx.find_root().obj
    if not isinstance(state, CliContext):
        raise FinlabError("invalid_context", "CLI configuration is unavailable.", exit_code=2)
    return state.load()


def _report(value: Any) -> None:
    """Call only with safe summaries, never full financial records/annotation."""
    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json")
    elif is_dataclass(value) and not isinstance(value, type):
        value = asdict(value)
    typer.echo(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False, default=str))


def _run(action: Callable[[], Any]) -> None:
    try:
        result = action()
        if result is not None:
            _report(result)
            status = result.get("status") if isinstance(result, dict) else getattr(result, "status", None)
            exit_code = {"unavailable": 3, "partial": 5, "annotation_incomplete": 6}.get(status)
            if exit_code is not None:
                raise typer.Exit(exit_code)
    except FinlabError as exc:
        _report({"status": "failed", "code": exc.code, "message": exc.message})
        raise typer.Exit(exc.exit_code) from None
    except OSError:
        _report({"status": "failed", "code": "io_failure", "message": "Local I/O failed."})
        raise typer.Exit(5) from None
    except ValidationError:
        # Pydantic's detailed exception contains input values. Do not emit it
        # through a terminal/log that may later be copied to a coding agent.
        _report({"status": "failed", "code": "invalid_artifact", "message": "Artifact contract is invalid."})
        raise typer.Exit(4) from None


@app.callback(invoke_without_command=True)
def root(
    ctx: typer.Context,
    config_path: Annotated[Path | None, typer.Option("--config", help="UTF-8 YAML config.")] = None,
    show_version: Annotated[bool, typer.Option("--version", help="Show package version.")] = False,
) -> None:
    """Display version or help without loading PDF, OCR, or model libraries."""
    ctx.obj = CliContext(config_path)
    if show_version:
        try:
            typer.echo(version("finance-models-lab"))
        except PackageNotFoundError:
            typer.echo("source-checkout")
        raise typer.Exit()
    if ctx.invoked_subcommand is None:
        typer.echo(ctx.get_help())


@storage_app.command("probe")
def storage_probe(ctx: typer.Context) -> None:
    """Read storage identity without creating directories or binding it."""
    from finlab.store import LocalStore

    _run(lambda: LocalStore(_config(ctx)).probe())


@storage_app.command("init")
def storage_init(
    ctx: typer.Context,
    bind: Annotated[bool, typer.Option("--bind", help="Write the explicit dataset binding.")] = False,
) -> None:
    from finlab.store import LocalStore

    _run(lambda: LocalStore(_config(ctx)).initialize(bind=bind))


@storage_app.command("verify")
def storage_verify(ctx: typer.Context) -> None:
    """User-invoked integrity inspection; never run automatically as a test."""
    from finlab.store import LocalStore

    _run(lambda: LocalStore(_config(ctx)).verify())


@storage_app.command("recover")
def storage_recover(
    ctx: typer.Context,
    abandon_unavailable: Annotated[list[str] | None, typer.Option(
        "--abandon-unavailable",
        help="Exact attempt ID; operator asserts external quiescence for missing unit metadata.",
    )] = None,
) -> None:
    """Inspect/record interrupted attempts only after owned workers terminate."""
    from finlab.store import LocalStore

    _run(lambda: LocalStore(_config(ctx)).recover(abandon_unavailable=abandon_unavailable))


@storage_app.command("backup")
def storage_backup(ctx: typer.Context, target: Path) -> None:
    from finlab.store import LocalStore

    def action() -> Any:
        with LocalStore(_config(ctx)).session() as session:
            return session.backup(target)
    _run(action)


@storage_app.command("restore")
def storage_restore(ctx: typer.Context, backup: Path) -> None:
    """Explicit restore into an empty configured target; never destructive repair."""
    from finlab.store import LocalStore

    _run(lambda: LocalStore(_config(ctx)).restore(backup))


@runtime_app.command("inspect")
def runtime_inspect(ctx: typer.Context) -> None:
    from finlab.platforms.runtime import readiness
    from finlab.store import LocalStore

    def action() -> Any:
        with LocalStore(_config(ctx)).session(write=False) as session:
            return readiness(session)
    _run(action)


@runtime_app.command("configure")
def runtime_configure(ctx: typer.Context, setup: Path) -> None:
    """Explicitly record the operator's prefetched local runtime configuration."""
    from finlab.platforms.runtime import configure_runtime
    from finlab.store import LocalStore
    from finlab.util import load_json

    def action() -> Any:
        prepared = load_json(setup)
        with LocalStore(_config(ctx)).session() as session:
            return configure_runtime(session, prepared)
    _run(action)


@app.command("doctor")
def doctor(ctx: typer.Context) -> None:
    """Read-only setup inspection. An inspection is not a confinement test pass."""
    from finlab.platforms.runtime import readiness
    from finlab.store import LocalStore

    def action() -> dict[str, Any]:
        store = LocalStore(_config(ctx))
        report: dict[str, Any] = {"storage": store.probe(), "execution_verified": False}
        with store.session(write=False) as session:
            report["runtime"] = readiness(session)
        return report
    _run(action)


@app.command("schema")
def schema(model: str = "statement") -> None:
    """Emit a current JSON schema directly from the installed typed contract."""
    from finlab.contracts import (
        EvidenceDocument, FrozenSplitManifest, PermissionRecord, ReviewRevision,
        StatementRecord,
    )

    def action() -> dict[str, Any]:
        models = {
            "statement": StatementRecord, "evidence": EvidenceDocument,
            "permission": PermissionRecord, "review": ReviewRevision,
            "splits": FrozenSplitManifest,
        }
        if model not in models:
            raise FinlabError("unknown_schema", "Choose statement/evidence/permission/review/splits.", exit_code=2)
        return models[model].model_json_schema()
    _run(action)


@source_app.command("list")
def source_list(ctx: typer.Context) -> None:
    def action() -> dict[str, Any]:
        return {"sources": [
            {"source_id": source.source_id, "kind": source.kind, "recursive": source.recursive}
            for source in _config(ctx).sources
        ]}
    _run(action)


@source_app.command("import")
def source_import(
    ctx: typer.Context,
    source_id: str,
    new_acquisition: Annotated[bool, typer.Option("--new-acquisition")] = False,
) -> None:
    from finlab.sources import import_source
    from finlab.store import LocalStore

    def action() -> Any:
        config = _config(ctx)
        source = config.source(source_id)
        with LocalStore(config).session() as session:
            return import_source(session, source, new_acquisition=new_acquisition)
    _run(action)


@app.command("process")
def process(
    ctx: typer.Context,
    document_id: Annotated[str | None, typer.Option("--document")] = None,
    adapter: Annotated[str, typer.Option("--adapter")] = "generic-v1",
) -> None:
    """Process one selected document or the bounded current catalog sequentially."""
    from finlab.batch import process_document
    from finlab.store import LocalStore

    def action() -> dict[str, Any]:
        summaries = []
        with LocalStore(_config(ctx)).session() as session:
            documents = [session.document(document_id)] if document_id else session.documents()
            for document in documents:
                result = process_document(session, document["document_id"], adapter=adapter)
                summaries.append({"document_id": document["document_id"], **result.model_dump(mode="json")})
        return {"status": "partial" if any(item["status"] != "succeeded" for item in summaries)
                else "completed", "documents": summaries, "execution_verified_by_build": False}
    _run(action)


@review_app.command("prepare")
def review_prepare(
    ctx: typer.Context,
    document_id: Annotated[str, typer.Option("--document")],
    evidence_artifact: Annotated[str | None, typer.Option("--evidence")] = None,
) -> None:
    """Write a new blind editable packet inside the private store's review/work."""
    from finlab.review import prepare_packet, write_packet
    from finlab.store import LocalStore

    def action() -> dict[str, Any]:
        with LocalStore(_config(ctx)).session() as session:
            packet = prepare_packet(session, document_id,
                                    evidence_artifact_id=evidence_artifact)
            target = session.config.storage.root / "review" / "work" / packet.packet_id
            session.guard(write=True)
            written = write_packet(packet, target)
            session.guard(write=True)
            return {"packet_id": packet.packet_id, "manifest_artifact_id": packet.manifest_ref.sha256,
                    "files": list(written.files), "created": written.created,
                    "blind": True}
    _run(action)


@review_app.command("bind")
def review_bind(
    ctx: typer.Context,
    packet_id: Annotated[str, typer.Option("--packet")],
    fields: Annotated[Path, typer.Option("--fields")],
    rows: Annotated[Path, typer.Option("--rows")],
    against_draft: Annotated[str | None, typer.Option("--against-draft")] = None,
) -> None:
    """Bind the user's completed sheets; detailed reports remain private artifacts."""
    from finlab.platforms.filesystem import read_path
    from finlab.review import bind_annotation, compare_with_draft
    from finlab.store import LocalStore
    from finlab.util import canonical_json

    def action() -> dict[str, Any]:
        limit = 33_554_432
        field_bytes, row_bytes = read_path(fields, limit), read_path(rows, limit)
        with LocalStore(_config(ctx)).session() as session:
            result = bind_annotation(session, packet_id, fields_csv=field_bytes,
                                     rows_csv=row_bytes)
            report_ref = session.publish_bytes(canonical_json(result.report), "application/json")
            report: dict[str, Any] = {
                "status": "bound" if result.candidate_ref is not None else "annotation_incomplete",
                "packet_id": packet_id, "candidate_id": result.candidate_id,
                "report_artifact_id": report_ref.sha256,
                "error_count": len(result.report.get("errors", [])),
            }
            if against_draft is not None and result.candidate_id is not None:
                comparison = compare_with_draft(session, result.candidate_id, against_draft)
                ref = session.publish_bytes(canonical_json(comparison), "application/json")
                report["comparison_artifact_id"] = ref.sha256
            return report
    _run(action)


@review_app.command("approve")
def review_approve(
    ctx: typer.Context,
    candidate_id: Annotated[str, typer.Option("--candidate")],
    review_record: Annotated[Path, typer.Option("--review-record")],
) -> None:
    """Record an explicit human attestation and immutable reviewed revision."""
    from finlab.review import approve_revision
    from finlab.store import LocalStore
    from finlab.util import load_json

    def action() -> dict[str, Any]:
        value = load_json(review_record)
        required = {"method", "annotator_id", "reviewer_id", "critical_fields_checked", "all_rows_checked"}
        if (not required <= set(value)
                or set(value) - required - {"second_pass_completed", "parent_revision_id", "issues"}
                or any(type(value[key]) is not bool for key in
                       ("critical_fields_checked", "all_rows_checked"))
                or ("second_pass_completed" in value and type(value["second_pass_completed"]) is not bool)):
            raise FinlabError("invalid_review_record", "Human review attestation fields are invalid.", exit_code=2)
        with LocalStore(_config(ctx)).session() as session:
            approval = approve_revision(session, candidate_id, **value)
            return {"revision_id": approval.revision.revision_id,
                    "revision_artifact_id": approval.revision_ref.sha256,
                    "record_artifact_id": approval.record_ref.sha256,
                    "attestation_artifact_id": approval.attestation_ref.sha256}
    _run(action)


@export_app.command("document")
def export_document(
    ctx: typer.Context,
    document_id: Annotated[str, typer.Option("--document")],
    state: Annotated[str, typer.Option("--state")],
    draft: Annotated[str | None, typer.Option("--draft")] = None,
    revision: Annotated[str | None, typer.Option("--revision")] = None,
    alignment: Annotated[str | None, typer.Option("--alignment")] = None,
) -> None:
    """Write exact selected JSON/CSV companions under their declared review state."""
    from finlab.csv_export import export_document as write_export
    from finlab.store import LocalStore

    def action() -> dict[str, Any]:
        with LocalStore(_config(ctx)).session() as session:
            result = write_export(session, document_id, state=state, draft_artifact_id=draft,
                                  revision_artifact_id=revision,
                                  alignment_manifest_artifact_id=alignment)
            return {"document_id": document_id, "state": state, "manifest": result.manifest}
    _run(action)


@dataset_app.command("freeze")
def dataset_freeze(
    ctx: typer.Context,
    spec_path: Annotated[Path | None, typer.Option("--spec")] = None,
    groups_path: Annotated[Path | None, typer.Option("--groups")] = None,
    manifest_id: Annotated[str | None, typer.Option("--manifest-id")] = None,
) -> None:
    """Freeze synthetic declarations or explicit locally curated correlation groups."""
    from finlab.release import freeze_splits, freeze_synthetic_splits, load_real_split_spec
    from finlab.store import LocalStore
    from finlab.synth.spec import load_spec
    from finlab.util import identity

    def action() -> Any:
        if (spec_path is None) == (groups_path is None):
            raise FinlabError("invalid_split_selection", "Choose exactly one of --spec or --groups.", exit_code=2)
        with LocalStore(_config(ctx)).session() as session:
            if spec_path is not None:
                return freeze_synthetic_splits(session, load_spec(spec_path), manifest_id=manifest_id)
            assert groups_path is not None
            spec = load_real_split_spec(groups_path)
            if manifest_id is not None and manifest_id != spec.manifest_id:
                raise FinlabError("split_manifest_mismatch", "--manifest-id differs from the grouped spec.", exit_code=2)
            return freeze_splits(session, manifest_id=spec.manifest_id, groups=spec.groups,
                                 spec_sha256=identity(spec), correlation_links=spec.correlation_links,
                                 grouping_complete=spec.grouping_complete)
    _run(action)


@dataset_app.command("export")
def dataset_export(
    ctx: typer.Context,
    selection: Annotated[Path, typer.Option("--selection")],
    split_manifest: Annotated[str, typer.Option("--split-manifest")],
    purpose: Annotated[str, typer.Option("--purpose")],
    task: Annotated[str, typer.Option("--task")] = "visible_extraction",
    release_id: Annotated[str | None, typer.Option("--release-id")] = None,
) -> None:
    """Export only explicitly selected labels through task and permission gates."""
    from finlab.release import export_dataset, load_release_selections
    from finlab.store import LocalStore

    def action() -> Any:
        selected = load_release_selections(selection)
        with LocalStore(_config(ctx)).session() as session:
            result = export_dataset(session, split_manifest, selected, purpose=purpose,
                                    task=task, release_id=release_id)
            return {"release_id": result.release_id,
                    "manifest_artifact_id": result.manifest.sha256,
                    "eligible_count": result.eligible_count,
                    "excluded_count": result.excluded_count, "label": result.label}
    _run(action)


@app.command("evaluate")
def evaluate(
    ctx: typer.Context,
    selection: Annotated[Path, typer.Option("--selection")],
    split_manifest: Annotated[str, typer.Option("--split-manifest")],
    task: Annotated[str, typer.Option("--task")] = "normalization",
    report_id: Annotated[str | None, typer.Option("--report-id")] = None,
) -> None:
    """Score exact selected label/prediction pairs; never infer a latest gold set."""
    from finlab.evaluate import load_evaluation_pairs, save_evaluation
    from finlab.store import LocalStore

    def action() -> Any:
        pairs = load_evaluation_pairs(selection)
        with LocalStore(_config(ctx)).session() as session:
            return save_evaluation(session, pairs, manifest_id=split_manifest,
                                   task=task, report_id=report_id)
    _run(action)


@synth_app.command("generate")
def synth_generate(
    ctx: typer.Context,
    spec_path: Annotated[Path, typer.Option("--spec")],
    split_manifest: Annotated[str, typer.Option("--split-manifest")],
    copy_to_source: Annotated[str | None, typer.Option("--copy-to-source")] = None,
) -> None:
    """Generate the bounded declared cases through the confined local worker."""
    from finlab.store import LocalStore
    from finlab.synth.service import generate_synthetic
    from finlab.synth.spec import load_spec

    def action() -> Any:
        spec = load_spec(spec_path)
        with LocalStore(_config(ctx)).session() as session:
            return generate_synthetic(session, split_manifest, spec=spec,
                                      copy_to_source=copy_to_source)
    _run(action)


@synth_app.command("approve-template")
def synth_approve_template(
    ctx: typer.Context,
    render_manifest: Annotated[str, typer.Option("--render-manifest")],
    review_record: Annotated[Path, typer.Option("--review-record")],
) -> None:
    """Record the user's explicit representative-page review, with no auto-pass."""
    from finlab.store import LocalStore
    from finlab.synth.records import RepresentativePage
    from finlab.synth.service import approve_template
    from finlab.util import load_json

    def action() -> Any:
        value = load_json(review_record)
        required = {"reviewer_id", "method", "human_reviewed", "representative",
                    "visible_fields_checked", "rows_checked"}
        if (not required <= set(value)
                or set(value) - required - {"findings", "unresolved_findings"}
                or any(type(value[key]) is not bool for key in
                       ("human_reviewed", "visible_fields_checked", "rows_checked"))
                or not isinstance(value["representative"], list)):
            raise FinlabError("invalid_review_record", "Template review fields are invalid.", exit_code=2)
        value["representative"] = [RepresentativePage.model_validate(item)
                                   for item in value["representative"]]
        with LocalStore(_config(ctx)).session() as session:
            return approve_template(session, render_manifest, **value)
    _run(action)


@pilot_app.command("fictional")
def pilot_fictional(
    ctx: typer.Context,
    spec_path: Annotated[Path, typer.Option("--spec")] = Path("configs/pilot-synth.json"),
) -> None:
    """Produce one finite fictional pilot with fixture-only labels and reports."""
    from finlab.pilot import run_fictional
    from finlab.store import LocalStore
    from finlab.synth.spec import load_spec

    def action() -> dict[str, Any]:
        spec = load_spec(spec_path)
        with LocalStore(_config(ctx)).session() as session:
            return run_fictional(session, spec)
    _run(action)


@synth_app.command("recipe-register")
def recipe_register(ctx: typer.Context, recipe: Path, recipe_id: str | None = None) -> None:
    from finlab.scale import register_recipe
    from finlab.store import LocalStore

    def action() -> dict:
        with LocalStore(_config(ctx)).session() as session:
            return register_recipe(session, recipe, recipe_id=recipe_id)
    _run(action)


@synth_app.command("recipe-freeze")
def recipe_freeze(ctx: typer.Context, recipe_id: str) -> None:
    from finlab.scale import freeze_recipe
    from finlab.store import LocalStore

    def action() -> dict:
        with LocalStore(_config(ctx)).session() as session:
            return freeze_recipe(session, recipe_id)
    _run(action)


@synth_app.command("recipe-from-profile")
def recipe_from_profile(ctx: typer.Context, recipe: Path, approval_artifact_id: str,
                        recipe_id: str | None = None) -> None:
    """Register a recipe with one approved geometry reference and trusted presets."""
    from finlab.scale import register_profile_recipe
    from finlab.store import LocalStore

    def action() -> dict:
        with LocalStore(_config(ctx)).session() as session:
            return register_profile_recipe(session, recipe, approval_artifact_id, recipe_id=recipe_id)
    _run(action)


@synth_app.command("case")
def scale_case(ctx: typer.Context, recipe_id: str, case_index: int = 0) -> None:
    from finlab.scale import generate_case
    from finlab.store import LocalStore

    def action() -> dict:
        with LocalStore(_config(ctx)).session() as session:
            return generate_case(session, recipe_id, case_index)
    _run(action)


@synth_app.command("wording-register")
def wording_register(ctx: typer.Context, wording: Path) -> None:
    from finlab.synth.wording import load_wording_pool, MAX_ARTIFACT_BYTES
    from finlab.store import LocalStore

    def action() -> dict:
        pool = load_wording_pool(wording)
        with LocalStore(_config(ctx)).session() as session:
            ref = session.publish_file(wording, "application/json", max_bytes=MAX_ARTIFACT_BYTES)
            if ref.sha256 != pool.wording_id:
                raise FinlabError("input_changed", "Accepted wording changed during registration.")
            session.put_named("wording", ref.sha256, ref)
            return {"artifact_sha256": ref.sha256, "status": "ready"}
    _run(action)


@format_app.command("prepare")
def format_prepare(ctx: typer.Context, document_id: str) -> None:
    from finlab.formats import propose_profile
    from finlab.store import LocalStore

    def action() -> dict:
        with LocalStore(_config(ctx)).session() as session:
            ref = propose_profile(session, document_id)
            return {"document_id": document_id, "profile_artifact_id": ref.sha256,
                    "status": "proposed"}
    _run(action)


@format_app.command("approve")
def format_approve(ctx: typer.Context, profile_artifact_id: str, reviewer_id: str,
                   template_layout: str, group_id: str, template_family_id: str | None = None,
                   visible_layout_checked: bool = False, permission_checked: bool = False) -> None:
    from finlab.formats import approve_profile
    from finlab.store import LocalStore

    def action() -> dict:
        with LocalStore(_config(ctx)).session() as session:
            ref = approve_profile(session, profile_artifact_id, reviewer_id=reviewer_id,
                template_layout=template_layout, group_id=group_id,
                template_family_id=template_family_id,
                visible_layout_checked=visible_layout_checked, permission_checked=permission_checked)
            return {"artifact_sha256": ref.sha256, "status": "approved"}
    _run(action)


@synth_app.command("approve-recipe")
def recipe_approve(ctx: typer.Context, recipe_id: str, reviewer_id: str,
    representative_case_indices: Annotated[list[int], typer.Option("--representative")],
    method: str = "single_annotator_two_pass", human_reviewed: bool = False,
    visible_fields_checked: bool = False, rows_checked: bool = False) -> None:
    from finlab.release import approve_recipe_templates
    from finlab.store import LocalStore

    def action() -> dict:
        with LocalStore(_config(ctx)).session() as session:
            ref = approve_recipe_templates(session, recipe_id, reviewer_id=reviewer_id,
                method=method, human_reviewed=human_reviewed,
                representative_case_indices=representative_case_indices,
                visible_fields_checked=visible_fields_checked, rows_checked=rows_checked,
                findings=[], unresolved_findings=[])
            return {"artifact_sha256": ref.sha256, "status": "approved"}
    _run(action)


@dataset_app.command("release-register")
def release_register(ctx: typer.Context, spec: Path, release_id: str | None = None) -> None:
    from finlab.shards import register_release
    from finlab.store import LocalStore

    def action() -> dict:
        with LocalStore(_config(ctx)).session() as session:
            return register_release(session, spec, release_id=release_id)
    _run(action)


def _temporal_action(operation: Callable[[], Any]) -> Any:
    """Keep SDK errors, addresses and stack locals out of terminal summaries."""
    try:
        return operation()
    except FinlabError:
        raise
    except ImportError:
        raise FinlabError("orchestration_missing", "Install the orchestration extra.", exit_code=2) from None
    except Exception:
        raise FinlabError("temporal_operation_failed", "Local Temporal operation could not complete.", exit_code=5) from None


@temporal_app.command("namespace-init")
def temporal_namespace(address: str = "127.0.0.1:7233", namespace: str = "finlab") -> None:
    def action() -> dict:
        import asyncio
        from finlab.orchestration.client import bootstrap_namespace
        from finlab.orchestration.settings import TemporalSettings
        asyncio.run(bootstrap_namespace(TemporalSettings(address=address, namespace=namespace)))
        return {"status": "ready"}
    _run(lambda: _temporal_action(action))


@temporal_app.command("worker")
def temporal_worker(ctx: typer.Context, address: str = "127.0.0.1:7233", namespace: str = "finlab",
                    task_queue: str = "finlab-domain-v1", max_pending: int = 8) -> None:
    def action() -> None:
        import asyncio
        from finlab.coordinator import RuntimeCoordinator
        from finlab.orchestration.settings import TemporalSettings
        from finlab.orchestration.worker import run_worker
        from finlab.scale import command_handlers
        config = _config(ctx)
        settings = TemporalSettings(address=address, namespace=namespace, task_queue=task_queue)

        async def serve() -> None:
            async with RuntimeCoordinator(config, command_handlers(), max_pending=max_pending) as coordinator:
                await run_worker(settings, coordinator)
        asyncio.run(serve())
    _run(lambda: _temporal_action(action))


@temporal_app.command("start")
def temporal_start(kind: str, workflow_id: str, document_id: str = "", recipe_id: str = "",
    release_id: str = "", artifact_sha256: str = "", approval_artifact_sha256: str = "",
    shard_count: int = 0, start: int = 0, window_size: int = 32,
    address: str = "127.0.0.1:7233", namespace: str = "finlab", task_queue: str = "finlab-domain-v1") -> None:
    def action() -> dict:
        import asyncio
        from finlab.orchestration.client import connect, start_workflow
        from finlab.orchestration.models import WorkflowRequest
        from finlab.orchestration.settings import TemporalSettings
        settings = TemporalSettings(address=address, namespace=namespace, task_queue=task_queue)
        request = WorkflowRequest(document_id=document_id, recipe_id=recipe_id, release_id=release_id,
            artifact_sha256=artifact_sha256, approval_artifact_sha256=approval_artifact_sha256,
            shard_count=shard_count, start=start, window_size=window_size)

        async def submit() -> None:
            client = await connect(settings)
            await start_workflow(client, kind, request, workflow_id, settings)
        asyncio.run(submit())
        return {"workflow_id": workflow_id, "status": "running"}
    _run(lambda: _temporal_action(action))


@temporal_app.command("signal")
def temporal_signal(workflow_id: str, signal: str, approval_artifact_sha256: str = "",
    address: str = "127.0.0.1:7233", namespace: str = "finlab") -> None:
    def action() -> dict:
        import asyncio
        from finlab.orchestration.client import connect, signal_workflow, cancel_workflow
        from finlab.orchestration.settings import TemporalSettings

        async def send() -> None:
            client = await connect(TemporalSettings(address=address, namespace=namespace))
            if signal == "cancel-active":
                await cancel_workflow(client, workflow_id)
            else:
                await signal_workflow(client, workflow_id, signal,
                                       approval_artifact_sha256=approval_artifact_sha256)
        asyncio.run(send())
        return {"workflow_id": workflow_id, "status": "ready"}
    _run(lambda: _temporal_action(action))


@temporal_app.command("status")
def temporal_status(workflow_id: str, address: str = "127.0.0.1:7233", namespace: str = "finlab") -> None:
    def action() -> dict:
        import asyncio
        from finlab.orchestration.client import connect, query_workflow
        from finlab.orchestration.settings import TemporalSettings

        async def query() -> dict:
            return await query_workflow(await connect(TemporalSettings(address=address, namespace=namespace)), workflow_id)
        return asyncio.run(query())
    _run(lambda: _temporal_action(action))


def main() -> None:
    """Installed console entry point; user execution is separate from code review."""
    app()
