"""The ladder of a task: `task new`, `task plan`, `run start`, `run batch` and `eval report`."""

from collections.abc import Sequence
from typing import Final

from pydantic import BaseModel

from subledger.api import batch, evaluation, run
from subledger.api.context import open_project
from subledger.api.features.common import (
    RUN_OPTION,
    TASK_OPTION,
    Feature,
    Operation,
    command,
    flag,
    operation,
    option,
    tool,
)
from subledger.api.models import (
    CommandSpec,
    EvalOutput,
    EvalReportRequest,
    RunBatchRequest,
    RunStartRequest,
    RunStartResult,
    TaskNewRequest,
    TaskNewResult,
    TaskPlanRequest,
)
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.operation import OpResult
from subledger.planner import Plan
from subledger.presets.install import install_preset
from subledger.presets.loader import load_presets
from subledger.shapes.enums import Shape
from subledger.taskspec.history import save_task
from subledger.taskspec.loader import load_task_text
from subledger.taskspec.models import TaskSpec
from subledger.taskspec.template import render_template

__all__ = ["FEATURE"]

_APPROVAL: Final = (
    "Nothing is carved or locked. The owner approves this task file by running `data carve` at a "
    "terminal."
)


def _custom(name: str, description: str, labels: list[str]) -> TaskSpec:
    """The Classify template with the caller's name, description and labels."""
    template = load_task_text(render_template(Shape.CLASSIFY, name), name)
    field = str(template.shape_config["label_field"])
    output: dict[str, object] = {
        **template.output_schema,
        "properties": {field: {"type": "string", "enum": list(labels)}},
    }
    # Validated again as a whole: `model_validate` here, the task rules when it is saved.
    return TaskSpec.model_validate(
        {
            **template.model_dump(mode="json", by_alias=True),
            "description": description,
            "shape_config": {**template.shape_config, "labels": list(labels)},
            "output_schema": output,
        }
    )


def _new_task(request: TaskNewRequest) -> OpResult[BaseModel]:
    """`task.new`: write `tasks/<name>/task.yaml`. It carves and locks nothing."""
    custom = (request.name, request.description, request.label or None)
    if (request.recipe is None) == all(value is None for value in custom) or (
        request.recipe is None and None in custom
    ):
        message = "Give --recipe, or --name, --description and --label for a custom task."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    project = open_project(request.project)
    store = project.protected().root
    if request.recipe is not None:
        preset = next((p for p in load_presets() if p.manifest.id == request.recipe), None)
        if preset is None:
            message = "--recipe is not a recipe id of `preset list`."
            raise SubledgerError(ErrorCode.E_VALIDATION, message)
        install_preset(preset, project.root, store=store)
        spec = preset.task
    else:
        spec = _custom(str(request.name), str(request.description), request.label)
    saved = save_task(project.root, spec, store=store)
    return OpResult(
        data=TaskNewResult(
            task=spec.name,
            version=spec.version,
            path=saved.path.relative_to(project.root).as_posix(),
            spec_hash=saved.spec_hash,
            next_step=_APPROVAL,
        )
    )


def _operations(_commands: Sequence[CommandSpec]) -> tuple[tuple[str, Operation], ...]:
    return (
        operation("task.new", TaskNewRequest, TaskNewResult, _new_task, mutating=True),
        operation("task.plan", TaskPlanRequest, Plan, run.task_plan),
        operation("run.start", RunStartRequest, RunStartResult, run.start_run, mutating=True),
        operation(
            "run.batch", RunBatchRequest, batch.RunBatchResult, batch.run_batch, mutating=True
        ),
        operation("eval.report", EvalReportRequest, EvalOutput, evaluation.read_eval),
    )


FEATURE = Feature(
    operations=_operations,
    commands=(
        command(
            "task new",
            "task.new",
            "Write a task file from a recipe or from a custom Classify description. It carves and "
            "locks nothing: the owner approves the file by running `data carve` at a terminal.",
            "task-new-result",
            args=(
                option("--recipe", "str", "Recipe id from `preset list`."),
                option("--name", "str", "Name of a custom task."),
                option("--description", "str", "What a custom task decides."),
                option("--label", "str", "A label of a custom task. Repeatable.", repeatable=True),
            ),
            mutating=True,
        ),
        command(
            "task plan",
            "task.plan",
            "Show which rungs of the ladder this machine can train and which one is next. Needs "
            "a completed `data carve`. Trains nothing.",
            "plan",
            args=(
                TASK_OPTION,
                option(
                    "--family",
                    "choice",
                    "Pin one model family. Default: auto.",
                    choices=[
                        "auto",
                        "classic",
                        "embedding_head",
                        "encoder_finetune",
                        "reranker",
                        "lora",
                    ],
                ),
            ),
            errors=(3, 4, 7),
        ),
        command(
            "run start",
            "run.start",
            "Train the comparators and one rung of a carved task and measure them on the dev "
            "split. Needs a completed `data carve` and the dataset id it returned. Returns when "
            "training is done, with the run id (run_...) that `eval run` and `predict run` need.",
            "run-start-result",
            args=(
                TASK_OPTION,
                option(
                    "--dataset",
                    "str",
                    "Dataset id (ds_...) to train on. Repeatable.",
                    required=True,
                    repeatable=True,
                ),
                option(
                    "--rung",
                    "str",
                    "Rung to serve: a method or model id of `task plan`, or `auto` for its next "
                    "rung. Default: tfidf_logreg.",
                ),
                option(
                    "--backend",
                    "str",
                    "Backend of the served rung. Default: the one the plan names.",
                ),
                option("--seed", "int", "Random seed. Default: 1337."),
                option(
                    "--param",
                    "str",
                    "Backend parameter as KEY=VALUE (int, str or bool). Repeatable.",
                    repeatable=True,
                ),
                flag(
                    "--lookup-first",
                    "Serve the payee lookup where it is sure and the rung's model elsewhere.",
                ),
                option("--blend-rung", "str", "Join a second model: its method or model id."),
                option("--blend-backend", "str", "Backend of the second model."),
                option(
                    "--blend-param",
                    "str",
                    "Parameter of the second model as KEY=VALUE. Repeatable.",
                    repeatable=True,
                ),
                option(
                    "--blend-percent",
                    "int",
                    "Weight of the first model in the blend, 0 to 100. Default: 50.",
                ),
            ),
            mutating=True,
            errors=(3, 4, 5, 7, 8),
        ),
        command(
            "run batch",
            "run.batch",
            "Do several `run start` calls from one YAML or JSON file, one after another. A run "
            "that fails does not stop the next one; the exit code is then the first failure's. "
            "Returns the run id and dev result of each.",
            "run-batch-result",
            args=(
                TASK_OPTION,
                option(
                    "--dataset",
                    "str",
                    "Dataset id (ds_...) to train on. Repeatable.",
                    required=True,
                    repeatable=True,
                ),
                option(
                    "--file",
                    "path",
                    "`runs:`, a list of 1 to 50 items with rung, backend, seed, params (a map), "
                    "lookup_first, name and blend (rung, backend, params, first_percent).",
                    required=True,
                ),
            ),
            mutating=True,
            errors=(3, 4, 5, 7, 8),
        ),
        command(
            "eval report",
            "eval.report",
            "Show the stored report of a run. Evaluates nothing.",
            "report",
            args=(RUN_OPTION,),
            errors=(3, 4),
        ),
    ),
    tools=(
        tool(
            "task_new",
            "task.new",
            "task new",
            "{recipe?, name?, description?, labels?, project?}",
            "TaskNewResult",
            "Write a task file from a recipe, or from a name, description and labels. Trains, "
            "carves and locks nothing. A person checks the file and carves it at a terminal.",
            milestone="M1",
        ),
        tool(
            "task_plan",
            "task.plan",
            "task plan",
            "{task, family?, project?}",
            "Plan",
            "Show which rungs this machine can train and which one is next. family pins one model "
            "family (default auto). Trains nothing.",
            milestone="M1",
        ),
        tool(
            "task_run",
            "run.start",
            "run start",
            "{task, datasets, backend?, seed?, rung?, params?, lookup_first?, blend_rung?, "
            "blend_backend?, blend_params?, blend_percent?, project?}",
            "RunStartResult",
            "Train the comparators and one rung of a task on one or more datasets. rung is a "
            "method or model id of task_plan, or auto (default tfidf_logreg). params holds "
            "KEY=VALUE strings. lookup_first serves the payee lookup where it is sure and the "
            "model elsewhere. blend_rung joins a second model by a fixed weight. improve in "
            "the result says whether the dev target was met and what to try next.",
        ),
        tool(
            "task_batch",
            "run.batch",
            "run batch",
            "{task, datasets, file, project?}",
            "RunBatchResult",
            "Do several task_run calls from one YAML or JSON file inside the project, one after "
            "another. Its key runs lists items with rung, backend, seed, params, "
            "lookup_first, name and blend.",
            milestone="M1",
        ),
        tool(
            "eval_report",
            "eval.report",
            "eval report",
            "{run, project?}",
            "Report",
            "Return the stored report of a run.",
            milestone="M1",
        ),
    ),
)
