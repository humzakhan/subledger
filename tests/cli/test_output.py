"""One envelope on stdout, and the matching exit code."""

import json
import logging
import os
import warnings
from pathlib import Path

import pytest

from subledger.api import registry
from subledger.core.errors import ErrorCode, ErrorItem, SubledgerError
from subledger.core.exitcodes import exit_code_for

# One call per command in the table. Most fail for want of a project; all must print one envelope.
_CALLS = (
    ("project", "init", "{tmp}/new"),
    ("data", "carve", "--task", "tag-memo", "{tmp}/none.csv", "--provenance", "synthetic"),
    ("run", "start", "--task", "tag-memo", "--dataset", "ds_0000000000000000"),
    ("eval", "run", "--task", "tag-memo", "--run", "run_0000000000000000"),
    ("model", "promote", "--task", "tag-memo", "--run", "run_0000000000000000"),
    ("predict", "run", "--task", "tag-memo", "--run", "run_0000000000000000", "--input", "{{}}"),
    ("commands",),
    ("schema", "envelope"),
    ("doctor",),
    ("schema", "no-such-type"),
    ("run", "start"),
    ("no-such-command",),
)


def _no_constant(text: str) -> None:
    raise AssertionError(f"not strict JSON: {text}")


def test_req_013_03_one_envelope_on_stdout(
    cli,
    cli_process,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-013-03: With `--json`, every command MUST write exactly one envelope line to stdout
    (compact JSON, one trailing newline, no NaN) and nothing else, and library warnings, `print`
    calls and log records MUST go to stderr or be suppressed."""
    monkeypatch.chdir(tmp_path)
    for call in _CALLS:
        args = [part.format(tmp=tmp_path.as_posix()) for part in call]
        line = cli_process(*args, "--json").stdout
        assert line.endswith("\n"), call
        assert line.count("\n") == 1, call
        document = json.loads(line, parse_constant=_no_constant)
        assert line == json.dumps(document, separators=(",", ":"), ensure_ascii=False) + "\n", call
        assert "ok" in document, call

    original = registry.OPERATIONS["meta.commands"]

    def noisy(request, dry_run):
        print("noise from print")  # noqa: T201
        os.write(1, b"noise on file descriptor 1\n")
        logging.getLogger("noisy").error("noise from logging")
        warnings.warn("noise from warnings", stacklevel=1)
        return original.handler(request, dry_run)

    monkeypatch.setitem(registry.OPERATIONS, "meta.commands", original._replace(handler=noisy))
    result = cli("commands", "--json")
    assert result.envelope["ok"] is True
    assert "noise" not in result.stdout


def test_req_013_04_exit_code_matches_envelope(
    cli,
    cli_process,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-013-04: The process exit code MUST equal `exit_code_for` of the envelope, for success
    and for each error code that the commands in the table can return."""
    monkeypatch.chdir(tmp_path)

    def expected(envelope: dict) -> int:
        return int(exit_code_for([ErrorItem.model_validate(e) for e in envelope["errors"]]))

    for call in _CALLS:
        args = [part.format(tmp=tmp_path.as_posix()) for part in call]
        result = cli_process(*args, "--json")
        assert result.code == expected(result.envelope), call

    original = registry.OPERATIONS["meta.commands"]
    for code in ErrorCode:

        def fail(request, dry_run, code=code):
            raise SubledgerError(code, "Injected.")

        monkeypatch.setitem(registry.OPERATIONS, "meta.commands", original._replace(handler=fail))
        result = cli("commands", "--json")
        assert result.error_code == code.value
        assert result.code == expected(result.envelope), code


def test_req_013_22_human_mode(cli, tmp_path: Path) -> None:
    """REQ-013-22: In human mode a command MUST print a one-line summary on success, MUST print
    `error[CODE]: message` and `hint: ...` on stderr on failure, and MUST use the same exit code
    as JSON mode."""
    root = str(tmp_path / "shown")
    created = cli("project", "init", root)
    assert (created.code, created.stdout.count("\n")) == (0, 1), created.stdout
    assert created.stdout.startswith("ok: project_id=")
    for call in (("commands",), ("schema", "report"), ("preset", "list", "--project", root)):
        assert cli(*call).stdout.count("\n") == 1, call

    failing = ("eval", "report", "--run", "run_0000000000000000", "--project", root)
    human = cli(*failing)
    assert human.code == cli(*failing, "--json").code != 0
    assert human.stderr.startswith("error[E_RUN_NOT_FOUND]: ")
    assert "\nhint: " in human.stderr
