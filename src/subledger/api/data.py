"""Operations on datasets."""

import json
from pathlib import Path
from typing import Literal

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    JsonValue,
    RootModel,
    ValidationError,
    field_validator,
)

from subledger.api.context import load_task, open_project, redacted
from subledger.api.models import DataCarveRequest
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.inputs import open_caller_file
from subledger.core.operation import OpResult
from subledger.core.privacy import PrivacyClass
from subledger.data.corrections import correct
from subledger.data.holdout import carve
from subledger.data.importer import read_caller_bytes
from subledger.data.later_import import import_rows
from subledger.data.models import CarveRequest, ImportMapping, ImportRequest
from subledger.data.profile import (
    DatasetProfile,
    SourceProfile,
    profile_dataset,
    profile_source,
)
from subledger.scoring.report import scorer_hash
from subledger.storage.project import Project

__all__ = [
    "DataCorrectRequest",
    "DataImportRequest",
    "DataProfileRequest",
    "ProfileResult",
    "carve_data",
    "correct_data",
    "import_data",
    "profile_data",
]


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    project: Path | None = None
    task: str


class DataImportRequest(_Request):
    file: Path
    provenance: Literal["real", "synthetic"]
    mapping_file: Path | None = None
    strict: bool = False


class DataProfileRequest(_Request):
    """A dataset of the task, or a source file that no carve has taken yet."""

    dataset: str | None = None
    file: Path | None = None
    mapping_file: Path | None = None


class DataCorrectRequest(_Request):
    row_id: str
    correct_output: dict[str, JsonValue]

    @field_validator("correct_output", mode="before")
    @classmethod
    def _from_json_text(cls, value: object) -> object:
        """A command line gives the object as JSON text."""
        return json.loads(value) if isinstance(value, str) else value


class ProfileResult(RootModel[DatasetProfile | SourceProfile]):
    """What `data.profile` returns: of a dataset, or of a source file."""


def read_mapping(path: Path | None, project: Project) -> ImportMapping | None:
    if path is None:
        return None
    try:
        store = project.protected().root
        with open_caller_file(path, project.root, store=store) as handle:
            text = handle.read().decode("utf-8")
        return ImportMapping.model_validate(yaml.safe_load(text))
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError):
        message = "The mapping file could not be read as a mapping."
        raise SubledgerError(ErrorCode.E_VALIDATION, message) from None


def carve_data(request: DataCarveRequest) -> OpResult[BaseModel]:
    """`data.carve`: returns `ImportResult` (SPEC-006)."""
    if request.file is None and not request.resume:
        message = "Give the source FILE, or --resume to continue a pending carve."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    project = open_project(request.project)
    spec = load_task(project, request.task)
    content = None
    if request.file is not None and not request.resume:
        content = read_caller_bytes(request.file, project)  # once: the carve parses these bytes
    result = carve(
        project,
        CarveRequest(
            task=spec.name,
            file=request.file or Path(),  # ignored with `resume`
            content=content,
            provenance=request.provenance,
            mapping=read_mapping(request.mapping_file, project),
            resume=request.resume,
        ),
        scorer_hash=scorer_hash(),
    )
    return OpResult[BaseModel](
        data=result.data,
        warnings=redacted(result.warnings, spec.privacy.privacy_class.value),
    )


def import_data(request: DataImportRequest) -> OpResult[BaseModel]:
    """`data.import`: returns `ImportResult`. A person runs it; it has no MCP tool."""
    project = open_project(request.project)
    spec = load_task(project, request.task)
    result = import_rows(
        project,
        ImportRequest(
            task=spec.name,
            file=request.file,
            provenance=request.provenance,
            mapping=read_mapping(request.mapping_file, project),
            strict=request.strict,
        ),
    )
    return OpResult[BaseModel](
        data=result.data,
        warnings=redacted(result.warnings, spec.privacy.privacy_class.value),
    )


def profile_data(request: DataProfileRequest) -> OpResult[BaseModel]:
    """`data.profile`: a `DatasetProfile` of `dataset`, or a `SourceProfile` of `file`.

    For a `local_only` task the class names are left out of `label_counts` (REQ-013-35).
    """
    project = open_project(request.project)
    spec = load_task(project, request.task)
    if (request.dataset is None) is (request.file is None):
        message = "Give a dataset or a source file, not both."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    if request.file is not None:
        mapping = read_mapping(request.mapping_file, project)
        return OpResult[BaseModel](data=profile_source(project, spec, request.file, mapping))
    privacy_class = spec.privacy.privacy_class
    # A class relaxed in task.yaml after the carve is refused, not believed.
    project.protected().check_binding(spec.name, privacy_class=privacy_class.value)
    profile = profile_dataset(project, spec.name, request.dataset or "")
    if privacy_class is PrivacyClass.LOCAL_ONLY:
        profile = profile.model_copy(update={"label_counts": {}})
    return OpResult[BaseModel](data=profile)


def correct_data(request: DataCorrectRequest) -> OpResult[BaseModel]:
    """`data.correct`: returns `CorrectionResult`, the same whether applied or queued."""
    project = open_project(request.project)
    spec = load_task(project, request.task)
    result = correct(project, spec.name, request.row_id, request.correct_output)
    return OpResult[BaseModel](data=result)
