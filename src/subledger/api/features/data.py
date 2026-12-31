"""Data: `data carve`, `data import`, `data profile`, `data readiness` and `data correct`."""

from collections.abc import Sequence

from subledger.api import data, readiness
from subledger.api.features.common import (
    TASK_OPTION,
    Feature,
    Operation,
    argument,
    command,
    flag,
    operation,
    option,
    tool,
)
from subledger.api.models import CommandSpec, DataCarveRequest
from subledger.data.corrections import CorrectionResult
from subledger.data.models import ImportResult

__all__ = ["FEATURE"]


def _operations(_commands: Sequence[CommandSpec]) -> tuple[tuple[str, Operation], ...]:
    return (
        operation("data.carve", DataCarveRequest, ImportResult, data.carve_data, mutating=True),
        operation(
            "data.import", data.DataImportRequest, ImportResult, data.import_data, mutating=True
        ),
        operation("data.profile", data.DataProfileRequest, data.ProfileResult, data.profile_data),
        operation(
            "data.readiness",
            readiness.DataReadinessRequest,
            readiness.DatasetReadiness,
            readiness.data_readiness,
        ),
        operation(
            "data.correct",
            data.DataCorrectRequest,
            CorrectionResult,
            data.correct_data,
            mutating=True,
        ),
    )


FEATURE = Feature(
    operations=_operations,
    commands=(
        command(
            "data carve",
            "data.carve",
            "Import the first CSV, JSON Lines or Parquet file of a task, split it and lock the "
            "holdout. A person must run this before any agent has seen the source file; an agent "
            "rehearses with --provenance synthetic only. The source file is moved into the "
            "protected store. Needs a project and a task. Returns the dataset id (ds_...) and the "
            "isolation tier.",
            "import-result",
            args=(
                argument("FILE", "path", "The source file. Omit with --resume.", required=False),
                TASK_OPTION,
                option(
                    "--provenance",
                    "choice",
                    "real or synthetic: what the source file holds. Ignored with --resume.",
                    required=True,
                    choices=["real", "synthetic"],
                ),
                option("--mapping-file", "path", "YAML or JSON file that maps columns to fields."),
                flag("--resume", "Continue a carve that stopped part way."),
            ),
            mutating=True,
            errors=(6, 8),
        ),
        command(
            "data import",
            "data.import",
            "Add a later CSV, JSON Lines or Parquet file to a task whose holdout is locked. A "
            "person runs this. Rows that the frozen split sends to the holdout are dropped. "
            "Returns the dataset id (ds_...).",
            "import-result",
            args=(
                argument("FILE", "path", "The source file."),
                TASK_OPTION,
                option(
                    "--provenance",
                    "choice",
                    "real or synthetic: what the source file holds.",
                    required=True,
                    choices=["real", "synthetic"],
                ),
                option("--mapping-file", "path", "YAML or JSON file that maps columns to fields."),
                flag("--strict", "Import nothing when any row is quarantined."),
            ),
            mutating=True,
            errors=(3, 6, 7, 8),
        ),
        command(
            "data profile",
            "data.profile",
            "Count the rows and classes of a dataset (--dataset), or of a source file before the "
            "carve (--file). A file gives aggregates only.",
            "dataset-profile",
            args=(
                TASK_OPTION,
                option("--dataset", "str", "Dataset id (ds_...)."),
                option("--file", "path", "A CSV, JSON Lines or Parquet source file."),
                option("--mapping-file", "path", "YAML or JSON file that maps columns to fields."),
            ),
            errors=(6, 8),
        ),
        command(
            "data readiness",
            "data.readiness",
            "Say whether the visible rows of a task can support a monthly replay: totals, "
            "field completeness, month coverage and categories with little earlier history. "
            "Aggregates only; small counts are withheld. Writes nothing.",
            "dataset-readiness",
            args=(
                TASK_OPTION,
                option(
                    "--dataset",
                    "str",
                    "Dataset id (ds_...). Repeatable. Default: every dataset of the task.",
                    repeatable=True,
                ),
                option(
                    "--tune-months", "int", "Months before each test month to tune on. Default: 2."
                ),
                option("--min-test", "int", "Fewest rows of a test month. Default: 50."),
            ),
            errors=(3, 6, 7, 8),
        ),
        command(
            "data correct",
            "data.correct",
            "Send the right output for a row id. A row you can see is corrected; any other id is "
            "queued for a person. The answer is the same.",
            "correction-result",
            args=(
                TASK_OPTION,
                option("--row-id", "str", "Row id (row_...).", required=True),
                option("--correct-output", "str", "The right output, as JSON.", required=True),
            ),
            mutating=True,
            errors=(3, 7),
        ),
    ),
    tools=(
        tool(
            "data_carve",
            "data.carve",
            "data carve",
            "{task, file?, provenance, mapping_file?, resume?, project?}",
            "ImportResult",
            "Import the first labelled file of a task and lock its test split. "
            "Real data must be carved by a person on the command line.",
        ),
        tool(
            "data_profile",
            "data.profile",
            "data profile",
            "{task, dataset?, file?, mapping_file?, project?}",
            "DatasetProfile | SourceProfile",
            "Count the rows and classes of a dataset, or of a source file before the carve.",
            milestone="M1",
        ),
        tool(
            "submit_correction",
            "data.correct",
            "data correct",
            "{task, row_id, correct_output}",
            "CorrectionResult",
            "Send the right output for a row. Rows you cannot see are queued for a person.",
            profile="use",
            milestone="M1",
        ),
    ),
)
