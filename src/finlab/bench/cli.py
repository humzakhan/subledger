"""Lazy benchmark CLI bindings."""
from pathlib import Path
from functools import wraps
import typer
from .common import DEFAULT

app = typer.Typer(help='Frozen synthetic multi-provider benchmark.')

def safe(action):
    @wraps(action)
    def wrapped(*args, **kwargs):
        try: return action(*args, **kwargs)
        except (ValueError, KeyError, TypeError, OSError, ExceptionGroup):
            typer.echo('Benchmark operation refused or failed; inspect configuration, hashes, budget and local run artifacts.', err=True)
            raise typer.Exit(2) from None
    return wrapped


@app.command()
@safe
def freeze(root: Path = DEFAULT) -> None:
    from .freeze import freeze as action
    typer.echo(action(root))

@app.command()
@safe
def sanity(root: Path = DEFAULT) -> None:
    from .score import sanity as action
    typer.echo(action(root))

@app.command()
@safe
def run(model: str = typer.Option(...), set: str = typer.Option(...), root: Path = DEFAULT,
        registry: Path = Path('bench/models.yaml'), usd_cap: str = '1', concurrency: int | None = None,
        limit: int | None = None, stub: bool = False, retry_errors: bool = False, key_file: Path | None = None, min_interval_s: float = 0) -> None:
    from .run import run as action
    typer.echo(action(model,set,root,registry,usd_cap,concurrency,limit,stub,retry_errors,key_file,min_interval_s))

@app.command()
@safe
def score(root: Path = DEFAULT) -> None:
    from .score import score as action
    typer.echo(action(root))

@app.command()
@safe
def report(root: Path = DEFAULT) -> None:
    from .report import report as action
    typer.echo(action(root))
