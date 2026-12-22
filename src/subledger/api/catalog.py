"""`COMMANDS`: every M0 command as data (SPEC-013 section 1.3).

This tuple is the single source. The CLI tree and `commands --json` are both generated from it.
It lives in `api` so that `meta.commands` can return it (`api` must not import `cli`).
"""

from typing import Final, Literal

from subledger.api.models import ArgSpec, CommandSpec

__all__ = ["COMMANDS", "MONEY_HINT", "arg_dest"]

# The help of `predict run --input` and the hint for a money field. The field names are spelled
# out because an MCP `use` client cannot run the command (REQ-013-39).
MONEY_HINT: Final = (
    "Money is an object with amount_minor (integer minor units) and currency (3-letter code). "
    "Run `subledger schema money`."
)


def arg_dest(arg: ArgSpec) -> str:
    """Return the request field that an argument or option fills."""
    return arg.name.lstrip("-").replace("-", "_").lower()


type _ArgType = Literal["str", "int", "path", "bool", "choice"]


def _argument(name: str, type_: _ArgType, help_: str, *, required: bool = True) -> ArgSpec:
    return ArgSpec(
        name=name,
        kind="argument",
        type=type_,
        required=required,
        choices=None,
        repeatable=False,
        help=help_,
    )


def _option(  # noqa: PLR0913 - one parameter per ArgSpec field, so the table stays data
    name: str,
    type_: _ArgType,
    help_: str,
    *,
    required: bool = False,
    choices: list[str] | None = None,
    repeatable: bool = False,
) -> ArgSpec:
    return ArgSpec(
        name=name,
        kind="option",
        type=type_,
        required=required,
        choices=choices,
        repeatable=repeatable,
        help=help_,
    )


def _flag(name: str, help_: str) -> ArgSpec:
    return ArgSpec(
        name=name,
        kind="flag",
        type="bool",
        required=False,
        choices=None,
        repeatable=False,
        help=help_,
    )


# SPEC-013 section 1.9. `model.promote` has no tool: promotion is a human step (ADR-017).
_MCP_TOOLS = {
    "project.init": "project_init",
    "data.carve": "data_carve",
    "run.start": "task_run",
    "eval.run": "eval_run",
    "predict.run": "predict",
    "meta.commands": "commands",
    "meta.schema": "schema",
    "meta.doctor": "doctor",
}


def _command(  # noqa: PLR0913 - one parameter per CommandSpec column of SPEC-013 1.3
    path: str,
    operation: str,
    summary: str,
    output_type: str,
    *,
    args: tuple[ArgSpec, ...] = (),
    mutating: bool = False,
    interactive_only: bool = False,
    errors: tuple[int, ...] = (),
) -> CommandSpec:
    return CommandSpec(
        path=path.split(),
        summary=summary,
        operation=operation,
        args=list(args),
        mutating=mutating,
        costly=False,
        supports_dry_run=False,
        supports_idempotency=False,
        interactive_only=interactive_only,
        output_type=output_type,
        exit_codes=sorted({0, 1, 2, *errors}),
        mcp_tool=_MCP_TOOLS.get(operation),
    )


_TASK = _option(
    "--task", "str", "Task name: the directory under tasks/ that holds task.yaml.", required=True
)
_RUN = _option("--run", "str", "Run id (run_...) that `run start` returned.", required=True)

COMMANDS: Final[tuple[CommandSpec, ...]] = (
    _command(
        "project init",
        "project.init",
        "Create a new project (one set of books) in PATH, with its protected store outside it. "
        "Run this first; then add tasks/<task>/task.yaml.",
        "project-info",
        args=(
            _argument("PATH", "path", "Directory to create the project in."),
            _option("--name", "str", "Project name. Default: the directory name."),
            _option("--budget-usd", "str", "Total spend cap in USD as a decimal string."),
            _option("--eval-quota", "int", "How many holdout evaluations a task may run."),
            _option("--min-cell-size", "int", "Smallest group size a report may show."),
        ),
        mutating=True,
    ),
    _command(
        "data carve",
        "data.carve",
        "Import the first CSV or Parquet file of a task, split it and lock the holdout. A person "
        "must run this before any agent has seen the source file; an agent rehearses with "
        "--provenance synthetic only. The source file is moved into the protected store. Needs a "
        "project and a task. Returns the dataset id (ds_...) and the isolation tier.",
        "import-result",
        args=(
            _argument("FILE", "path", "The source file. Omit with --resume.", required=False),
            _TASK,
            _option(
                "--provenance",
                "choice",
                "real or synthetic: what the source file holds. Ignored with --resume.",
                required=True,
                choices=["real", "synthetic"],
            ),
            _option("--mapping-file", "path", "YAML or JSON file that maps columns to fields."),
            _flag("--resume", "Continue a carve that stopped part way."),
        ),
        mutating=True,
        errors=(6, 8),
    ),
    _command(
        "run start",
        "run.start",
        "Train the four rungs of a carved task and measure them on the dev split. Needs a "
        "completed `data carve` and the dataset id it returned. Returns when training is done, "
        "with the run id (run_...) that `eval run` and `predict run` need.",
        "run-start-result",
        args=(
            _TASK,
            _option(
                "--dataset",
                "str",
                "Dataset id (ds_...) to train on. Repeatable.",
                required=True,
                repeatable=True,
            ),
            _option("--backend", "str", "Training backend. Default: local-cpu."),
            _option("--seed", "int", "Random seed. Default: 1337."),
            _option(
                "--param",
                "str",
                "Backend parameter as KEY=VALUE (int, str or bool). Repeatable.",
                repeatable=True,
            ),
        ),
        mutating=True,
        errors=(7, 8),
    ),
    _command(
        "eval run",
        "eval.run",
        "Score a finished run on the locked holdout and apply the gate. Needs a run id. Each call "
        "uses one holdout evaluation. A local_only task returns a ReportRef; the full report stays "
        "in the run directory.",
        "report",
        args=(_TASK, _RUN),
        mutating=True,
        errors=(4, 8),
    ),
    _command(
        "model promote",
        "model.promote",
        "Ask to promote a run to champion. In M0 this only refuses: a smoke or failed gate exits 4 "
        "and a passing real gate exits 6, because a person must confirm at a terminal (M1).",
        "champion",
        args=(_TASK, _RUN),
        mutating=True,
        interactive_only=True,
        errors=(4, 6, 8),
    ),
    _command(
        "predict run",
        "predict.run",
        "Predict labels for new inputs with a run's serving model. Needs a run id and --input or "
        "--file. Exit 6 means at least one item needs a person to review it. A local_only task "
        "returns counts and a result_ref only; raw items go to the protected store.",
        "predict-result",
        args=(
            _TASK,
            _RUN,
            _option(
                "--input",
                "str",
                f"One input object, or an array of them, as JSON text. {MONEY_HINT}",
            ),
            _option("--file", "path", "A JSON object, JSON array or JSON Lines file of inputs."),
        ),
        mutating=True,
        errors=(6, 8),
    ),
    _command(
        "commands",
        "meta.commands",
        "List every command with its arguments, output type and exit codes. Start here.",
        "command-catalog",
    ),
    _command(
        "schema",
        "meta.schema",
        "Print the JSON Schema of a named type.",
        "json-schema",
        args=(
            _argument(
                "TYPE",
                "str",
                "One of: envelope, error-item, task-spec, job-spec, report, import-result, "
                "capabilities, artifact-manifest, project-config, predict-result, command-catalog, "
                "run-start-result, doctor-report, money.",
            ),
        ),
    ),
    _command(
        "doctor",
        "meta.doctor",
        "Check Python, packages, the project, the protected store and each task's isolation tier. "
        "Exit 3 means a check failed.",
        "doctor-report",
        errors=(3,),
    ),
)
