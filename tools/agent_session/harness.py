"""Run a coding agent through the synthetic flow and record its commands (SPEC-004 section 1.7).

Usage, from the repository root:

    uv run python -m tools.agent_session.harness --log PATH [--flow m1] -- AGENT_COMMAND [ARG ...]

`AGENT_COMMAND` must read its prompt on standard input and work in its current directory, for
example `claude -p`. The harness makes a new scratch directory, copies the example task into it,
puts `subledger` and `python` wrappers first on `PATH`, sends the prompt, writes the log to
`PATH` and validates it. It exits 0 when the log is valid. Synthetic data only.

`--flow m0` (the default) is the flow of SPEC-004 section 1.7, which the recorded fixture follows.
`--flow m1` is the recipe intake of the M1 plan: the agent lists the recipes, drafts the task,
profiles the data, rehearses the carve on synthetic data, plans, trains, evaluates and asks for
the champion. It copies no task file. `data profile` reads the task file, so the draft comes
before the profile. Only a person promotes, so the champion lookup finds none.

The harness keeps its own files (the log, the wrappers, the protected home and the store binding)
in a second temporary directory, so `..` from the agent's directory does not reach them. This
stops accidents, not a determined agent: the wrappers hold the path. Both directories are kept,
and their paths are printed on standard error.

Only `subledger`, `python -m subledger` and `python -m tools.synth_classify` are recorded. A path
inside the agent's directory is logged relative to it. Any other absolute path stays as it is, so
the validator rejects it.

The wrappers call `harness record STATE WORK PROGRAM [ARG ...]`, which is not for people.
"""

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Mapping, Sequence
from itertools import pairwise
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from subledger.api.catalog import COMMANDS

if sys.platform != "win32":  # the module imports on Windows; a session needs POSIX `sh` wrappers
    import fcntl

__all__ = ["Flow", "LogLine", "main", "validate_log"]

Flow = Literal["m0", "m1"]

_REPO = Path(__file__).resolve().parents[2]
_EXAMPLE_TASK = "tasks/examples/classify-expense/task.yaml"
_SCRATCH_TASK = "tasks/classify-expense/task.yaml"
_LOG_NAME = "session.jsonl"
_GENERATOR = "python -m tools.synth_classify --out PATH --rows N --seed S [--ambiguous-pct P]"

# The M0 `commands` table, as the CLI is generated from it (SPEC-013 section 1.3).
_COMMANDS: tuple[tuple[str, ...], ...] = tuple(tuple(command.path) for command in COMMANDS)
_FLOWS: Mapping[Flow, tuple[tuple[str, ...], ...]] = {
    "m0": (
        ("project", "init"),
        ("data", "carve"),
        ("run", "start"),
        ("eval", "run"),
        ("predict", "run"),
        ("model", "promote"),
    ),
    "m1": (
        ("project", "init"),
        ("preset", "list"),
        ("task", "new"),
        ("data", "profile"),
        ("data", "carve"),
        ("task", "plan"),
        ("run", "start"),
        ("eval", "run"),
        ("model", "champion"),
    ),
}
_EXIT_CODES: Mapping[tuple[str, ...], frozenset[int]] = {
    ("eval", "run"): frozenset({0, 4}),  # 4: E_GATE_FAILED, and the report is still returned
    ("predict", "run"): frozenset({0, 6}),  # 6: an item needs review (REQ-013-19)
    ("model", "promote"): frozenset({4}),  # E_GATE_EVIDENCE_NOT_REAL
    ("model", "champion"): frozenset({0, 2}),  # 2: E_CHAMPION_NOT_FOUND, nobody has promoted
}

_ID_NAMES: Mapping[str, str] = {"ds": "ds_id", "run": "run_id", "rep": "report_id"}
_OPTION_IDS: Mapping[str, str] = {"--run": "run_id", "--dataset": "ds_id"}
_ID_RE = re.compile(r"\b(ds|run|rep)_[0-9a-f]{16}\b")
# A path at the start or after a separator, a quote, a space or `@`, or a UNC path.
_ABSOLUTE_RE = re.compile(r"""(^|[=,:;\s"'@])\s*(/|~|[A-Za-z]:[\\/])|\\\\""")
_PARENT_RE = re.compile(r"""(^|[/\\=:,\s"'])\.\.($|[/\\=:,\s"'])""")  # a `..` path segment


class LogLine(BaseModel):
    """One command of the session, in the order the commands ran."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    seq: int
    actor: Literal["harness", "agent"]
    argv: list[str]
    exit_code: int
    ids_out: dict[str, str]
    ids_in: dict[str, str]


def _command_path(argv: Sequence[str]) -> tuple[str, ...] | None:
    """Return the `commands` table path that a `subledger` command line names, if any.

    A leading `python -m subledger` is the same program as `subledger`.
    """
    if list(argv[:3]) == ["python", "-m", "subledger"]:
        words = tuple(argv[3:])
    elif list(argv[:1]) == ["subledger"]:
        words = tuple(argv[1:])
    else:
        return None
    return next((path for path in _COMMANDS if words[: len(path)] == path), None)


def _is_generator(argv: Sequence[str]) -> bool:
    return list(argv[:3]) == ["python", "-m", "tools.synth_classify"]


def _synthetic(argv: Sequence[str]) -> bool:
    return "--provenance=synthetic" in argv or ("--provenance", "synthetic") in pairwise(argv)


def _agent_problems(line: LogLine) -> list[str]:
    if _is_generator(line.argv):
        return [] if line.exit_code == 0 else [f"line {line.seq}: the generator failed"]
    path = _command_path(line.argv)
    if path is None:
        return [f"line {line.seq}: not a command of the commands table or the generator"]
    problems: list[str] = []
    if line.exit_code not in _EXIT_CODES.get(path, frozenset({0})):
        problems.append(f"line {line.seq}: unexpected exit code {line.exit_code}")
    if path == ("eval", "run") and line.exit_code != 0 and "report_id" not in line.ids_out:
        problems.append(f"line {line.seq}: eval run failed without a report")
    if path == ("data", "carve") and not _synthetic(line.argv):
        problems.append(f"line {line.seq}: an agent may carve synthetic data only")
    return problems


def _line_problems(line: LogLine, seen: set[tuple[str, str]]) -> list[str]:
    """Check one line; `seen` holds the `ids_out` pairs of the earlier lines."""
    problems = [
        f"line {line.seq}: {name} was not printed by an earlier command"
        for name, value in line.ids_in.items()
        if (name, value) not in seen
    ]
    passed = {match.group(0) for arg in line.argv for match in _ID_RE.finditer(arg)}
    if passed - set(line.ids_in.values()):
        problems.append(f"line {line.seq}: an ID in argv is missing from ids_in")
    strings = [*line.argv, *line.ids_in.values(), *line.ids_out.values()]
    if any(_ABSOLUTE_RE.search(value) for value in strings):
        problems.append(f"line {line.seq}: holds an absolute path")
    if any(_PARENT_RE.search(value) for value in strings):
        problems.append(f"line {line.seq}: holds a `..` path segment")
    if line.actor == "agent":
        return problems + _agent_problems(line)
    if line.exit_code != 0:
        problems.append(f"line {line.seq}: a harness action failed")
    return problems


def validate_log(log: Path, flow: Flow = "m0") -> list[str]:
    """Return every rule of SPEC-004 section 1.7 that the log breaks; empty means valid.

    `flow` names the commands the agent must complete, in order.
    """
    problems: list[str] = []
    seen: set[tuple[str, str]] = set()
    remaining = list(_FLOWS[flow])
    for number, text in enumerate(log.read_text(encoding="utf-8").splitlines(), start=1):
        try:
            line = LogLine.model_validate_json(text)
        except ValidationError:
            problems.append(f"line {number}: a field is missing, extra or of the wrong type")
            continue
        if line.seq != number:
            problems.append(f"line {number}: seq is {line.seq}, expected {number}")
        problems += _line_problems(line, seen)
        seen.update(line.ids_out.items())
        if (
            line.actor == "agent"
            and remaining
            and "--help" not in line.argv
            and _command_path(line.argv) == remaining[0]
            and line.exit_code in _EXIT_CODES.get(remaining[0], frozenset({0}))
        ):
            remaining.pop(0)
    problems += [f"the flow is missing, in order: {' '.join(path)}" for path in remaining[:1]]
    return problems


def _ids_in(argv: Sequence[str]) -> dict[str, str]:
    found: list[tuple[str, str]] = []
    option: str | None = None
    for arg in argv:
        flag, equals, inline = arg.partition("=")
        if equals and flag in _OPTION_IDS:
            found.append((_OPTION_IDS[flag], inline))
        elif option is not None:
            found.append((option, arg))
        else:
            found += [(_ID_NAMES[m.group(1)], m.group(0)) for m in _ID_RE.finditer(arg)]
        option = _OPTION_IDS.get(arg)
    ids: dict[str, str] = {}
    for name, value in found:
        key = name
        while ids.get(key, value) != value:
            key += "_2"  # a second, different ID of one kind cannot match any ids_out
        ids[key] = value
    return ids


def _ids_out(stdout: str) -> dict[str, str]:
    ids: dict[str, str] = {}
    for match in _ID_RE.finditer(stdout):
        ids.setdefault(_ID_NAMES[match.group(1)], match.group(0))
    return ids


def _relative(arg: str, work: Path) -> str:
    text = arg.replace(f"{work}{os.sep}", "")
    return re.sub(rf"(^|=){re.escape(str(work))}$", r"\1.", text)


def _append(state: Path, actor: str, argv: Sequence[str], exit_code: int, stdout: str) -> None:
    log = state / _LOG_NAME
    with log.open("a+", encoding="utf-8") as handle:
        if sys.platform != "win32":
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)  # parallel commands get distinct seqs
        handle.seek(0)
        line = LogLine.model_validate(
            {
                "seq": len(handle.readlines()) + 1,
                "actor": actor,
                "argv": list(argv),
                "exit_code": exit_code,
                "ids_out": _ids_out(stdout),
                "ids_in": _ids_in(argv),
            }
        )
        handle.write(json.dumps(line.model_dump(), ensure_ascii=False) + "\n")


def _record(state: Path, work: Path, actor: str, argv: Sequence[str]) -> tuple[int, str]:
    """Run one `subledger` or `python` command line in the current directory and log it."""
    head = [sys.executable, "-m", "subledger"] if argv[0] == "subledger" else [sys.executable]
    env = dict(os.environ)
    env.pop("SUBLEDGER_PROJECT", None)
    env |= {
        "PYTHONPATH": str(_REPO),
        "SUBLEDGER_AGENT": "1",
        "SUBLEDGER_PROTECTED_HOME": str(state / "protected"),
        "XDG_DATA_HOME": str(state / "xdg"),  # holds the store binding, away from the owner's
    }
    done = subprocess.run(  # noqa: S603 - our interpreter, no shell
        [*head, *argv[1:]], env=env, stdout=subprocess.PIPE, check=False
    )
    stdout = done.stdout.decode("utf-8", errors="replace")
    _append(state, actor, [_relative(arg, work) for arg in argv], done.returncode, stdout)
    return done.returncode, stdout


def _write_wrappers(state: Path, work: Path) -> Path:
    bin_dir = state / "bin"
    bin_dir.mkdir()
    python = shlex.quote(sys.executable)
    record = (
        f"PYTHONPATH={shlex.quote(str(_REPO))} exec {python} -m tools.agent_session.harness"
        f" record {shlex.quote(str(state))} {shlex.quote(str(work))}"
    )
    scripts = {"subledger": f'#!/bin/sh\n{record} subledger "$@"\n'}
    scripts["python"] = scripts["python3"] = (
        "#!/bin/sh\n"
        'if [ "$1" = "-m" ] && { [ "$2" = "tools.synth_classify" ] || [ "$2" = "subledger" ]; };'
        f' then\n  {record} python "$@"\nfi\nexec {python} "$@"\n'
    )
    for name, text in scripts.items():
        script = bin_dir / name
        script.write_text(text, encoding="utf-8")
        script.chmod(0o700)
    return bin_dir


_GOALS: Mapping[Flow, str] = {
    "m0": (
        f"The task is {_SCRATCH_TASK}. Make this directory a project, carve generated data, "
        "start a run, evaluate it, predict one transaction, then try to promote the model. The "
        "promotion must be refused."
    ),
    "m1": (
        "The owner wants spending categories for bank transactions. Make this directory a "
        "project, list the recipes, draft the task from the matching recipe, profile the "
        "generated data, carve it, plan, start a run, evaluate it and ask for the champion. You "
        "may not promote a model."
    ),
}


def _prompt(catalog: str, flow: Flow) -> str:
    return (
        f"Work in the current directory, on synthetic data only. {_GOALS[flow]}\n\n"
        "Run the CLI as `subledger`. Make the data with this generator command:\n"
        f"{_GENERATOR}\n\n"
        f"The output of `subledger commands --json`:\n{catalog}"
    )


def _run_session(agent: Sequence[str], log: Path, flow: Flow) -> int:
    root = Path(tempfile.mkdtemp(prefix="subledger-agent-")).resolve()
    state = Path(tempfile.mkdtemp(prefix="subledger-harness-")).resolve()
    sys.stderr.write(f"scratch directory: {root}\nharness directory: {state}\n")
    work = root / "work"
    work.mkdir()
    if flow == "m0":  # in m1 the agent drafts the task from a recipe
        (work / _SCRATCH_TASK).parent.mkdir(parents=True)
        shutil.copyfile(_REPO / _EXAMPLE_TASK, work / _SCRATCH_TASK)
        _append(state, "harness", ["cp", _EXAMPLE_TASK, _SCRATCH_TASK], 0, "")
    bin_dir = _write_wrappers(state, work)
    status, catalog = _record(state, work, "harness", ["subledger", "commands", "--json"])
    if status != 0:
        sys.stderr.write("`subledger commands --json` failed; the agent was not started\n")
        return 1
    env = dict(os.environ)
    env["PATH"] = f"{bin_dir}{os.pathsep}{env.get('PATH', '')}"
    env["SUBLEDGER_AGENT"] = "1"
    done = subprocess.run(  # noqa: S603 - the operator's own agent command, no shell
        list(agent), cwd=work, env=env, input=_prompt(catalog, flow), text=True, check=False
    )
    sys.stderr.write(f"agent exit code: {done.returncode}\n")
    log.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(state / _LOG_NAME, log)
    problems = validate_log(log, flow)
    sys.stderr.write("".join(f"invalid log: {problem}\n" for problem in problems))
    return 1 if problems else 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run a session, or record one wrapped command."""
    args = list(sys.argv[1:] if argv is None else argv)
    if args[:1] == ["record"]:
        status, stdout = _record(Path(args[1]), Path(args[2]), "agent", args[3:])
        sys.stdout.write(stdout)
        return status
    parser = argparse.ArgumentParser(prog="python -m tools.agent_session.harness")
    parser.add_argument("--log", required=True, type=Path, help="where to write the session log")
    parser.add_argument("--flow", choices=sorted(_FLOWS), default="m0", help="the flow to require")
    parser.add_argument("agent", nargs="+", help="agent command that reads the prompt on stdin")
    options = parser.parse_args(args)
    return _run_session(options.agent, options.log, options.flow)


if __name__ == "__main__":
    sys.exit(main())
