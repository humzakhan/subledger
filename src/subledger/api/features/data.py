"""Data: `data carve`."""

from collections.abc import Sequence

from subledger.api import data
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
from subledger.data.models import ImportResult

__all__ = ["FEATURE"]


def _operations(_commands: Sequence[CommandSpec]) -> tuple[tuple[str, Operation], ...]:
    return (
        operation("data.carve", DataCarveRequest, ImportResult, data.carve_data, mutating=True),
    )


FEATURE = Feature(
    operations=_operations,
    commands=(
        command(
            "data carve",
            "data.carve",
            "Import the first CSV or Parquet file of a task, split it and lock the holdout. A "
            "person must run this before any agent has seen the source file; an agent rehearses "
            "with --provenance synthetic only. The source file is moved into the protected store. "
            "Needs a project and a task. Returns the dataset id (ds_...) and the isolation tier.",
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
    ),
)
