"""The `subledger` entry point: parse argv, call `api`, print the envelope.

While an operation runs, stdout and stderr go to the null device, at both the Python and the file
descriptor level. So library prints, warnings, log records and child processes can neither spoil the
one envelope line (REQ-013-03) nor echo row content (REQ-013-35).
"""

import contextlib
import logging
import os
import sys
import warnings
from collections.abc import Generator, Iterator
from dataclasses import dataclass

import typer

from subledger.api import registry
from subledger.api.features.jobs import follow_job_events
from subledger.api.models import CommandSpec
from subledger.cli.commands import build_app
from subledger.cli.render import human_errors, human_summary
from subledger.core.envelope import Envelope
from subledger.core.errors import DEFAULT_HINTS, ErrorCode, ErrorItem
from subledger.core.exitcodes import exit_code_for
from subledger.core.operation import INTERNAL_MESSAGE

__all__ = ["main"]


@dataclass(slots=True)
class _Outcome:
    envelope: Envelope | None = None
    stream: Iterator[Envelope] | None = None  # `job events --follow`
    json_mode: bool = False
    unexpected: str | None = None  # the class name of an unexpected exception, nothing else


@contextlib.contextmanager
def _silenced() -> Generator[None]:
    sys.stdout.flush()
    sys.stderr.flush()
    saved = [os.dup(1), os.dup(2)]
    disabled = logging.root.manager.disable
    try:
        with open(os.devnull, "w", encoding="utf-8") as null:  # noqa: PTH123 - a device, not a path
            os.dup2(null.fileno(), 1)
            os.dup2(null.fileno(), 2)
            logging.disable(logging.CRITICAL)
            with (
                contextlib.redirect_stdout(null),
                contextlib.redirect_stderr(null),
                warnings.catch_warnings(),
            ):
                warnings.simplefilter("ignore")
                yield
    finally:
        logging.disable(disabled)
        for target, descriptor in enumerate(saved, start=1):
            os.dup2(descriptor, target)
            os.close(descriptor)


def _failure(code: ErrorCode, message: str) -> Envelope:
    return Envelope(
        ok=False,
        data=None,
        warnings=[],
        errors=[ErrorItem(code=code, message=message, hint=DEFAULT_HINTS[code])],
        run_id=None,
        job_id=None,
        cost_usd=None,
    )


def _usage_message(err: typer.TyperException) -> str:
    # Typer messages repeat what the caller typed, which may be row content. Name the option only.
    param = getattr(err, "param", None)
    name = None if param is None else param.opts[0]
    if name is None:
        return "The command line could not be parsed."
    return f"Missing or invalid value for {name}."


def _write(stream_name: str, text: str) -> None:
    stream = sys.stdout if stream_name == "stdout" else sys.stderr
    stream.flush()
    buffer = getattr(stream, "buffer", None)
    if buffer is None:
        stream.write(text)
    else:  # bytes keep UTF-8 and "\n" on every platform
        buffer.write(text.encode("utf-8"))
    stream.flush()


def _print(envelope: Envelope, *, json_mode: bool) -> None:
    if json_mode:
        _write("stdout", envelope.to_json_line())
    else:
        _write("stdout", human_summary(envelope))
        _write("stderr", human_errors(envelope))


def _follow(stream: Iterator[Envelope], *, json_mode: bool) -> int:
    """Print each envelope as it comes. Only the printing is outside the silenced block."""
    last: Envelope | None = None
    while True:
        try:
            with _silenced():
                envelope = next(stream, None)
        except Exception as err:  # noqa: BLE001 - the class name only (REQ-013-35)
            _write("stderr", f"unexpected {type(err).__name__}\n")
            envelope = _failure(ErrorCode.E_INTERNAL, INTERNAL_MESSAGE)
            stream = iter(())
        if envelope is None:
            return 0 if last is None else int(exit_code_for(last.errors))
        last = envelope
        _print(envelope, json_mode=json_mode)


def main(argv: list[str] | None = None) -> int:
    """Run one command and return its exit code."""
    args = sys.argv[1:] if argv is None else argv
    outcome = _Outcome(json_mode="--json" in args or os.environ.get("SUBLEDGER_JSON") == "1")

    def on_unexpected(err: Exception) -> None:
        outcome.unexpected = type(err).__name__

    def run(command: CommandSpec, values: dict[str, object], json_mode: bool) -> None:
        outcome.json_mode = outcome.json_mode or json_mode
        if command.operation == "job.events" and values.get("follow") is True:
            outcome.stream = follow_job_events(values)
            return
        with _silenced():
            outcome.envelope = registry.invoke(
                command.operation, values, on_unexpected=on_unexpected
            )

    try:
        command = typer.main.get_command(build_app(run))
        command.main(args=list(args), prog_name="subledger", standalone_mode=False)
    except typer.TyperException as err:
        outcome.envelope = _failure(ErrorCode.E_USAGE, _usage_message(err))
    except Exception as err:  # noqa: BLE001 - nothing but the class name may be printed (REQ-013-35)
        on_unexpected(err)
        outcome.envelope = _failure(ErrorCode.E_INTERNAL, INTERNAL_MESSAGE)

    if outcome.stream is not None:
        return _follow(outcome.stream, json_mode=outcome.json_mode)
    envelope = outcome.envelope
    if envelope is None:  # --help
        return 0
    if outcome.unexpected is not None:
        _write("stderr", f"unexpected {outcome.unexpected}\n")
    _print(envelope, json_mode=outcome.json_mode)
    return int(exit_code_for(envelope.errors))
