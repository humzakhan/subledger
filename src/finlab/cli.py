"""Informational CLI only. No collection, processing, or training commands yet."""

from importlib.metadata import version
from typing import Annotated

import typer

app = typer.Typer(
    help="Finance Models Lab scaffold. Processing commands are not implemented.",
    add_completion=False,
    no_args_is_help=False,
)


@app.callback(invoke_without_command=True)
def root(
    ctx: typer.Context,
    show_version: Annotated[bool, typer.Option("--version", help="Show package version.")] = False,
) -> None:
    """Display version or help without loading PDF, OCR, or model libraries."""
    if show_version:
        typer.echo(version("finance-models-lab"))
        return
    if ctx.invoked_subcommand is None:
        typer.echo(ctx.get_help())


def main() -> None:
    """Installed console entry point."""
    app()
