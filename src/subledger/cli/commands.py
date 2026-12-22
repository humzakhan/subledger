"""Build the Typer tree from `COMMANDS` (REQ-013-01). There is no second list of commands."""

import inspect
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Annotated

import typer

from subledger.api.catalog import COMMANDS, arg_dest
from subledger.api.models import ArgSpec, CommandSpec

__all__ = ["COMMANDS", "Run", "build_app"]

# (command, request fields that were given, --json was given)
type Run = Callable[[CommandSpec, dict[str, object], bool], None]

_TYPES: dict[str, type] = {"str": str, "choice": str, "int": int, "path": Path, "bool": bool}


def _parameter(arg: ArgSpec) -> inspect.Parameter:
    base: object = _TYPES[arg.type]
    if arg.repeatable:
        base = list[str]
    if not arg.required and arg.kind != "flag":
        base = base | None
    info = (
        typer.Argument(metavar=arg.name, help=arg.help)
        if arg.kind == "argument"
        else typer.Option(arg.name, help=arg.help)
    )
    default: object = inspect.Parameter.empty
    if arg.kind == "flag":
        default = False
    elif not arg.required:
        default = None
    return inspect.Parameter(
        arg_dest(arg),
        inspect.Parameter.KEYWORD_ONLY,
        default=default,
        annotation=Annotated[base, info],
    )


def _callback(command: CommandSpec, run: Run) -> Callable[..., None]:
    def callback(**values: object) -> None:
        json_mode = values.pop("json_mode") is True
        run(command, {k: v for k, v in values.items() if v is not None}, json_mode)

    parameters = [_parameter(arg) for arg in command.args]
    parameters += [
        inspect.Parameter(
            "project",
            inspect.Parameter.KEYWORD_ONLY,
            default=None,
            annotation=Annotated[Path | None, typer.Option("--project", help="Project directory.")],
        ),
        inspect.Parameter(
            "json_mode",
            inspect.Parameter.KEYWORD_ONLY,
            default=False,
            annotation=Annotated[
                bool, typer.Option("--json", help="Print the envelope as one JSON line.")
            ],
        ),
    ]
    # Typer reads the signature, so the data in COMMANDS becomes the options.
    callback.__signature__ = inspect.Signature(parameters)
    callback.__annotations__ = {p.name: p.annotation for p in parameters}
    return callback


def build_app(run: Run, commands: Sequence[CommandSpec] = COMMANDS) -> typer.Typer:
    """Return the command tree for `commands`."""
    app = typer.Typer(name="subledger", add_completion=False, help="Train small local models.")
    groups: dict[str, typer.Typer] = {}
    for command in commands:
        *nouns, verb = command.path
        parent = app
        if nouns:
            noun = nouns[0]
            if noun not in groups:
                groups[noun] = typer.Typer(help=f"Commands for {noun}.")
                app.add_typer(groups[noun], name=noun)
            parent = groups[noun]
        parent.command(verb, help=command.summary)(_callback(command, run))
    return app
