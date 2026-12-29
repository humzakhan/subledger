"""Scoring and the champion: the `eval`, `model` and `predict` commands that use a run."""

from collections.abc import Sequence

from subledger.api import evaluation, model, predict
from subledger.api.features.common import (
    RUN_OPTION,
    TASK_OPTION,
    Feature,
    Operation,
    argument,
    command,
    operation,
    option,
    tool,
)
from subledger.api.models import (
    CommandSpec,
    EvalCompareRequest,
    EvalOutput,
    EvalRunRequest,
    ModelPromoteRequest,
    PredictOutput,
)
from subledger.api.schemas import MONEY_HINT
from subledger.scoring.compare import Comparison
from subledger.scoring.models import Champion

__all__ = ["FEATURE"]


def _operations(_commands: Sequence[CommandSpec]) -> tuple[tuple[str, Operation], ...]:
    return (
        operation("eval.run", EvalRunRequest, EvalOutput, evaluation.run_eval, mutating=True),
        operation(
            "eval.compare", EvalCompareRequest, Comparison, evaluation.compare_eval, mutating=True
        ),
        operation(
            "model.promote", ModelPromoteRequest, Champion, model.promote_model, mutating=True
        ),
        operation("model.champion", model.ModelChampionRequest, Champion, model.show_champion),
        operation(
            "predict.run",
            predict.PredictRequest,
            PredictOutput,
            predict.run_predict,
            mutating=True,
        ),
    )


FEATURE = Feature(
    operations=_operations,
    commands=(
        command(
            "eval run",
            "eval.run",
            "Score a finished run on the locked holdout and apply the gate. Needs a run id. Each "
            "call uses one holdout evaluation. A local_only task returns a ReportRef; the full "
            "report stays in the run directory.",
            "report",
            args=(TASK_OPTION, RUN_OPTION),
            mutating=True,
            errors=(4, 8),
        ),
        command(
            "eval compare",
            "eval.compare",
            "Compare a finished run with another model on the same rows. A person runs this. FILE "
            "holds the rows of the carve, with the other model's label and whether it would file "
            "the row unreviewed. Returns totals only. --split holdout needs `eval run` first and "
            "uses one more holdout evaluation.",
            "comparison",
            args=(
                argument("FILE", "path", "The source rows with the other model's two columns."),
                TASK_OPTION,
                RUN_OPTION,
                option(
                    "--split",
                    "choice",
                    "The rows to compare on.",
                    required=True,
                    choices=["dev", "holdout"],
                ),
                option(
                    "--label-column", "str", "Column with the other model's label.", required=True
                ),
                option(
                    "--accepted-column",
                    "str",
                    "Column with true where the other model files the row, else false.",
                    required=True,
                ),
                option("--mapping-file", "path", "The mapping file of the carve."),
            ),
            mutating=True,
            errors=(3, 4, 6, 7, 8),
        ),
        command(
            "model promote",
            "model.promote",
            "Promote a run to champion. A person confirms by typing at the controlling terminal; "
            "an agent session or no terminal exits 6. A smoke or failed gate exits 4.",
            "champion",
            args=(TASK_OPTION, RUN_OPTION),
            mutating=True,
            interactive_only=True,
            errors=(4, 6, 8),
        ),
        command(
            "model champion",
            "model.champion",
            "Show which run is the champion of a task.",
            "champion",
            args=(TASK_OPTION,),
            errors=(8,),
        ),
        command(
            "predict run",
            "predict.run",
            "Predict labels for new inputs with the champion, or with --run's serving model. "
            "Needs --input or --file. Exit 6 means at least one item needs a person to review it. "
            "A local_only task returns counts and a result_ref only; raw items go to the protected "
            "store.",
            "predict-result",
            args=(
                TASK_OPTION,
                option("--run", "str", "The run id. Without it the champion predicts."),
                option(
                    "--input",
                    "str",
                    f"One input object, or an array of them, as JSON text. {MONEY_HINT}",
                ),
                option("--file", "path", "A JSON object, JSON array or JSON Lines file of inputs."),
            ),
            mutating=True,
            errors=(6, 8),
        ),
    ),
    tools=(
        tool(
            "eval_run",
            "eval.run",
            "eval run",
            "{task, run, project?}",
            "ReportRef | Report",
            "Evaluate a run. For a local_only task the result is a reference to the report.",
        ),
        tool(
            "predict",
            "predict.run",
            "predict run",
            "{task, run?, input?, file?, project?}",
            "PredictSummary | PredictResult",
            "Predict with the champion, or with a named run. Give exactly one of input (JSON text) "
            "and file. For a local_only task the result holds counts and a reference, no labels.",
            profile="use",
        ),
        tool(
            "model_champion",
            "model.champion",
            "model champion",
            "{task, project?}",
            "Champion",
            "Show which run is the champion of a task.",
        ),
    ),
)
