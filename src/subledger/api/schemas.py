"""The types that `schema` serves. The operation and its help read the same names."""

from typing import Final

from pydantic import BaseModel

from subledger.api.batch import RunBatchResult
from subledger.api.features import hardware, jobs
from subledger.api.models import (
    CommandCatalog,
    DoctorReport,
    JsonSchemaDocument,
    PredictResult,
    PredictSummary,
    ProjectInfo,
    ReportRef,
    RunStartResult,
    TaskNewResult,
)
from subledger.api.pipelines import (
    PipelineCancelResult,
    PipelinePlanResult,
    PipelineStateResult,
)
from subledger.api.readiness import DatasetReadiness
from subledger.api.replay import ReplayReport
from subledger.backends.base import ArtifactManifest, Capabilities, JobSpec
from subledger.core.envelope import Envelope
from subledger.core.errors import ErrorItem
from subledger.data.corrections import CorrectionResult
from subledger.data.models import ImportResult
from subledger.data.profile import DatasetProfile, SourceProfile
from subledger.hardware.profile import HardwareProfile
from subledger.improve.models import Improve
from subledger.jobs.models import JobRecord
from subledger.pipelines.reports import BlockListResult, BlockShowResult
from subledger.planner import Plan
from subledger.presets.listing import PresetList
from subledger.scoring.compare import Comparison
from subledger.scoring.models import Champion, Report
from subledger.storage.project import ProjectConfig
from subledger.taskspec.models import TaskSpec

__all__ = ["MONEY_HINT", "MONEY_SCHEMA", "SCHEMA_MODELS", "SCHEMA_NAMES"]

# The result models of `model list` and `model fetch` are private to their feature.
_HARDWARE: Final = dict(hardware.FEATURE.operations(()))

SCHEMA_MODELS: Final[dict[str, type[BaseModel]]] = {
    "envelope": Envelope,
    "error-item": ErrorItem,
    "task-spec": TaskSpec,
    "job-spec": JobSpec,
    "report": Report,
    "import-result": ImportResult,
    "dataset-profile": DatasetProfile,
    "dataset-readiness": DatasetReadiness,
    "source-profile": SourceProfile,
    "correction-result": CorrectionResult,
    "capabilities": Capabilities,
    "artifact-manifest": ArtifactManifest,
    "project-config": ProjectConfig,
    "predict-result": PredictResult,
    "command-catalog": CommandCatalog,
    "run-start-result": RunStartResult,
    "block-list-result": BlockListResult,
    "block-show-result": BlockShowResult,
    "pipeline-check-result": PipelinePlanResult,
    "pipeline-show-result": PipelineStateResult,
    "pipeline-cancel-result": PipelineCancelResult,
    "run-batch-result": RunBatchResult,
    "replay-report": ReplayReport,
    "improve": Improve,
    "comparison": Comparison,
    "doctor-report": DoctorReport,
    "project-info": ProjectInfo,
    "predict-summary": PredictSummary,
    "report-ref": ReportRef,
    "champion": Champion,
    "preset-list": PresetList,
    "task-new-result": TaskNewResult,
    "plan": Plan,
    "job-record": JobRecord,
    "event-list": jobs.EventList,
    "job-list": jobs.JobList,
    "model-list": _HARDWARE["model.list"].spec.response_model,
    "model-fetch-result": _HARDWARE["model.fetch"].spec.response_model,
    "hardware-profile": HardwareProfile,
    "json-schema": JsonSchemaDocument,
}
MONEY_SCHEMA: Final = "money"  # `$defs/money`, a definition with no model (REQ-013-39)
SCHEMA_NAMES: Final = (*SCHEMA_MODELS, MONEY_SCHEMA)

# The help of `predict run --input` and the hint for a money field. The field names are spelled
# out because an MCP `use` client cannot run the command (REQ-013-39).
MONEY_HINT: Final = (
    "Money is an object with amount_minor (integer minor units) and currency (3-letter code). "
    "Run `subledger schema money`."
)
