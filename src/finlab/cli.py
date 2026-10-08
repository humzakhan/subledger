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
app.add_typer(storage_app, name="storage")
app.add_typer(source_app, name="source")
app.add_typer(runtime_app, name="runtime")
app.add_typer(review_app, name="review")
app.add_typer(export_app, name="export")
app.add_typer(dataset_app, name="dataset")
app.add_typer(synth_app, name="synth")
app.add_typer(pilot_app, name="pilot")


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
def storage_recover(ctx: typer.Context) -> None:
    """Inspect/record interrupted attempts only after owned workers terminate."""
    from finlab.store import LocalStore

    _run(lambda: LocalStore(_config(ctx)).recover())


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
        return {"documents": summaries, "execution_verified_by_build": False}
    _run(action)


def main() -> None:
    """Installed console entry point; user execution is separate from code review."""
    app()
