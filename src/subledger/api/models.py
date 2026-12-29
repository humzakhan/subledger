"""Request and result models of the M0 operations (SPEC-013 section 1.4).

A request field name is the destination of its CLI argument: `--budget-usd` is `budget_usd` and
`PATH` is `path`. A surface can therefore build every request from `COMMANDS` alone.
`project` is the global `--project` option.
"""

from collections.abc import Callable
from pathlib import Path
from typing import BinaryIO, Final, Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, JsonValue, RootModel

from subledger.core import ErrorCode, SubledgerError
from subledger.improve.models import Improve
from subledger.scoring.models import Report

__all__ = [
    "ArgSpec",
    "CommandCatalog",
    "CommandSpec",
    "CommandsRequest",
    "DataCarveRequest",
    "DoctorCheck",
    "DoctorReport",
    "DoctorRequest",
    "EvalCompareRequest",
    "EvalOutput",
    "EvalReportRequest",
    "EvalRunRequest",
    "JsonSchemaDocument",
    "MatchPredictItem",
    "MatchPredictResult",
    "ModelPromoteRequest",
    "PipelineCheckResult",
    "PipelineRequest",
    "PipelineStep",
    "PredictItem",
    "PredictOutput",
    "PredictResult",
    "PredictSummary",
    "ProjectInfo",
    "ProjectInitRequest",
    "ReportRef",
    "RunBatchRequest",
    "RunStartRequest",
    "RunStartResult",
    "RungDev",
    "SchemaRequest",
    "TaskNewRequest",
    "TaskNewResult",
    "TaskPlanRequest",
    "pipeline_bytes",
]

_MAX_PIPELINE_BYTES: Final = 1_048_576


def pipeline_bytes(
    file: str | None, text: str | None, open_file: Callable[[str], BinaryIO]
) -> bytes:
    """The bytes of a pipeline given as a file or as text (SPEC-015 section 1.8): exactly one of
    the two, with one size limit. `read_document` reads either."""
    if (file is None) == (text is None):
        raise SubledgerError(ErrorCode.E_VALIDATION, "Give exactly one of `file` and `text`.")
    try:
        if text is not None:
            data = text.encode("utf-8")
        else:
            with open_file(str(file)) as handle:
                data = handle.read(_MAX_PIPELINE_BYTES + 1)
    except (OSError, UnicodeEncodeError):
        # no chain: the error of an encoder carries the text
        raise SubledgerError(ErrorCode.E_VALIDATION, "The pipeline cannot be read.") from None
    if len(data) > _MAX_PIPELINE_BYTES:
        raise SubledgerError(ErrorCode.E_VALIDATION, "The pipeline is larger than 1 MiB.")
    return data


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    project: Path | None = None


class ProjectInitRequest(_Request):
    path: Path
    name: str | None = None  # default: the directory name
    budget_usd: str | None = None  # decimal string; never a float
    eval_quota: int | None = None
    min_cell_size: int | None = None


class DataCarveRequest(_Request):
    task: str
    file: Path | None = None  # omitted with `resume`
    provenance: Literal["real", "synthetic"]
    mapping_file: Path | None = None
    resume: bool = False


class RunStartRequest(_Request):
    task: str
    # The second name of each list is the MCP input field of SPEC-013 section 1.9.
    dataset: list[str] = Field(validation_alias=AliasChoices("dataset", "datasets"))
    backend: str | None = None  # default: the backend the plan names
    rung: str = "tfidf_logreg"  # a method, a model id of the ladder, or `auto`
    seed: int = 1337
    param: list[str] = Field(  # each "KEY=VALUE"
        default_factory=list, validation_alias=AliasChoices("param", "params")
    )
    lookup_first: bool = False
    blend_rung: str | None = None  # a second model, joined with the first by a fixed weight
    blend_backend: str | None = None
    blend_param: list[str] = Field(
        default_factory=list, validation_alias=AliasChoices("blend_param", "blend_params")
    )
    blend_percent: int = Field(default=50, ge=0, le=100)  # the weight of the first model


class RunBatchRequest(_Request):
    task: str
    dataset: list[str] = Field(validation_alias=AliasChoices("dataset", "datasets"))
    file: Path


class TaskNewRequest(_Request):
    recipe: str | None = None
    name: str | None = None
    description: str | None = None
    label: list[str] = Field(default_factory=list, validation_alias=AliasChoices("label", "labels"))


class TaskPlanRequest(_Request):
    task: str
    family: Literal["auto", "classic", "embedding_head", "encoder_finetune", "reranker", "lora"] = (
        "auto"
    )


class PipelineRequest(_Request):
    """The pipeline, as a file or as text: exactly one (REQ-015-34). The CLI takes a file."""

    file: Path | None = None  # the pipeline file
    text: str | None = None  # the pipeline itself


class EvalReportRequest(_Request):
    run: str


class EvalRunRequest(_Request):
    task: str
    run: str


class EvalCompareRequest(_Request):
    task: str
    run: str
    file: Path
    split: Literal["dev", "holdout"]
    label_column: str
    accepted_column: str
    mapping_file: Path | None = None


class ModelPromoteRequest(_Request):
    task: str
    run: str


class CommandsRequest(_Request):
    pass


class SchemaRequest(_Request):
    type: str


class DoctorRequest(_Request):
    pass


class ProjectInfo(BaseModel):
    project_id: str
    name: str
    path: str
    schema_version: int
    created_at: str
    default_privacy_class: str


class RungDev(BaseModel):
    rung: str
    dev_correct: int
    n_dev: int
    threshold: float | None  # the frozen dev threshold of REQ-009-31; a metric, not money
    n_accepted: int  # dev rows at or above the threshold
    accepted_errors: int


class RunStartResult(BaseModel):
    run_id: str
    backend: str
    task: str
    dataset_ids: list[str]
    dataset_hash: str
    n_train: int
    n_dev: int
    rungs: list[RungDev]  # dev results only, never the holdout
    improve: Improve | None = None  # the target check and next steps; none when it failed


class PipelineStep(BaseModel):
    step: str
    uses: str  # "block@version"


class PipelineCheckResult(BaseModel):
    """What the file says, and nothing from the data."""

    name: str
    task: str
    pipeline_hash: str
    n_steps: int
    steps: list[PipelineStep]  # in run order


class TaskNewResult(BaseModel):
    task: str
    version: int
    path: str  # relative to the project
    spec_hash: str
    next_step: str  # who approves the file, and how


class PredictItem(BaseModel):
    label: str
    confidence: float
    needs_review: bool


class PredictResult(BaseModel):
    run_id: str
    rung: str
    items: list[PredictItem]


class PredictSummary(BaseModel):
    run_id: str
    rung: str
    n_items: int
    n_needs_review: int
    result_ref: str


class MatchPredictItem(BaseModel):
    """One case of a Match task (SPEC-015 section 1.7). Each link is a pair of record IDs."""

    case_id: str
    links: list[tuple[str, str]]  # accepted
    review: list[tuple[str, str]]  # for a person to decide
    needs_review: bool


class MatchPredictResult(BaseModel):
    run_id: str
    rung: str
    items: list[MatchPredictItem]


class ReportRef(BaseModel):
    report_id: str
    run_id: str
    evidence: Literal["real", "smoke"]
    tier: str
    gate_passed: bool
    reason_codes: list[str]
    report_path: str  # relative to the project


class EvalOutput(RootModel[Report | ReportRef]):
    """The `data` of `eval.run`: `ReportRef` for a `local_only` task."""


class PredictOutput(RootModel[PredictSummary | PredictResult | MatchPredictResult]):
    """The `data` of `predict.run`: `PredictSummary` for a `local_only` task."""


class DoctorCheck(BaseModel):
    id: str
    status: Literal["ok", "warn", "fail"]
    message: str
    hint: str | None


class DoctorReport(BaseModel):
    ok: bool
    checks: list[DoctorCheck]


class ArgSpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str  # "PATH" for an argument, "--task" for an option or flag
    kind: Literal["argument", "option", "flag"]
    type: Literal["str", "int", "path", "bool", "choice"]
    required: bool
    choices: list[str] | None
    repeatable: bool
    help: str


class CommandSpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    path: list[str]
    summary: str
    operation: str  # key in OPERATIONS
    args: list[ArgSpec]
    mutating: bool
    costly: bool
    supports_dry_run: bool
    supports_idempotency: bool
    interactive_only: bool
    output_type: str
    exit_codes: list[int]
    mcp_tool: str | None


class CommandCatalog(BaseModel):
    catalog_version: Literal[1]
    commands: list[CommandSpec]


class JsonSchemaDocument(RootModel[dict[str, JsonValue]]):
    """The `data` of `schema TYPE`: the JSON Schema itself."""
