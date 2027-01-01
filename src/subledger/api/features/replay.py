"""Replay: `replay run` and `replay show` (SPEC-016 section 1.7)."""

from collections.abc import Sequence

from subledger.api import replay
from subledger.api.features.common import (
    RUN_OPTION,
    TASK_OPTION,
    Feature,
    Operation,
    command,
    operation,
    option,
    tool,
)
from subledger.api.models import CommandSpec

__all__ = ["FEATURE"]


def _operations(_commands: Sequence[CommandSpec]) -> tuple[tuple[str, Operation], ...]:
    return (
        operation(
            "replay.run",
            replay.ReplayRunRequest,
            replay.ReplayReport,
            replay.run_replay,
            mutating=True,
        ),
        operation("replay.show", replay.ReplayShowRequest, replay.ReplayReport, replay.show_replay),
    )


FEATURE = Feature(
    operations=_operations,
    commands=(
        command(
            "replay run",
            "replay.run",
            "Train each entry of a batch file on past months and count what it would have filed "
            "in the month after. Needs a task with a time split. Reads train and dev rows only. "
            "Returns counts, the run id and the chosen entry, if one qualifies.",
            "replay-report",
            args=(
                TASK_OPTION,
                option(
                    "--dataset",
                    "str",
                    "Dataset id (ds_...) to replay. Repeatable.",
                    required=True,
                    repeatable=True,
                ),
                option(
                    "--file",
                    "path",
                    "`runs:`, as for `run batch`. Entries of one name are the seeds of one "
                    "candidate. A lookup-first logreg embedding head can opt into one of "
                    "fallback_confidence: top_gap_logistic_v1 or "
                    "category_rerank: top5_neighbour_logit_v1. On the 4B FP16 embedding "
                    "benchmark, use category_rerank: qwen3_4b_fp16_v1 for the dedicated CUDA "
                    "reranker, and add rerank_confidence: evidence_logistic_v1 to fit its "
                    "confidence on earlier months. Or set agreement: top1_v1 with a "
                    "companion model.",
                    required=True,
                ),
                option("--windows", "int", "Test months, the last usable ones. Default: 8."),
                option(
                    "--tune-months", "int", "Months before each test month to tune on. Default: 2."
                ),
                option("--min-test", "int", "Fewest rows of a test month. Default: 50."),
                option(
                    "--confirm-months",
                    "int",
                    "Latest months that only check the choice. Default: 3.",
                ),
                option("--reference", "str", "Name to compare with. Default: the first entry."),
                option("--resume", "str", "Run id of an unfinished replay with the same inputs."),
                option(
                    "--keep-heads",
                    "bool",
                    "Keep the fitted linear heads of each window in the run folder. Default: off.",
                ),
            ),
            mutating=True,
            errors=(3, 4, 5, 7, 8),
        ),
        command(
            "replay show",
            "replay.show",
            "Show the stored report of a replay. Trains nothing.",
            "replay-report",
            args=(RUN_OPTION,),
            errors=(3, 4, 7),
        ),
    ),
    tools=(
        tool(
            "replay_run",
            "replay.run",
            "replay run",
            "{task, datasets, file, windows?, tune_months?, min_test?, confirm_months?, "
            "reference?, resume?, keep_heads?, project?}",
            "ReplayReport",
            "Train each entry of a batch file inside the project on past months and count what "
            "it would have filed in the month after. Returns counts per month, the failed "
            "entries and the chosen entry, if one qualifies.",
        ),
        tool(
            "replay_show",
            "replay.show",
            "replay show",
            "{run, project?}",
            "ReplayReport",
            "Return the stored report of a replay.",
        ),
    ),
)
