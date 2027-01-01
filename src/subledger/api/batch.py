"""`run batch`: the runs of one file, one after another (REQ-013-46)."""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from subledger.api.context import load_task, open_project
from subledger.api.models import RunBatchRequest, RungDev, RunStartRequest, RunStartResult
from subledger.api.run import is_embedding_benchmark, start_run
from subledger.core.errors import ErrorCode, ErrorItem, OpFailure, SubledgerError
from subledger.core.inputs import open_caller_file
from subledger.core.operation import OpResult
from subledger.improve.models import Improve
from subledger.storage.project import Project

__all__ = [
    "AGREEMENT_OPTIONS",
    "REPLAY_ONLY",
    "BlendEntry",
    "MemberEntry",
    "RunBatchResult",
    "RunEntry",
    "entry_request",
    "read_entries",
    "run_batch",
]

# Entry keys that change how a monthly replay answers. A normal run refuses them.
EXPERIMENT_OPTIONS = ("category_intelligence", "category_definitions", "rerank_history")
AGREEMENT_OPTIONS = ("agreement", "companion")
REPLAY_ONLY = (
    "fallback_confidence",
    "category_rerank",
    "rerank_confidence",
    *EXPERIMENT_OPTIONS,
    *AGREEMENT_OPTIONS,
)


class MemberEntry(BaseModel):
    """A second model beside the model of an entry."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    rung: str
    backend: str | None = None
    params: dict[str, bool | int | str] = {}


class BlendEntry(MemberEntry):
    """The second model of a blend. `first_percent` is the weight of the first one."""

    first_percent: int = Field(default=50, ge=0, le=100)


class RunEntry(BaseModel):
    """One batch run or monthly replay candidate."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    rung: str = "tfidf_logreg"
    backend: str | None = None
    seed: int = 1337
    params: dict[str, bool | int | str] = {}
    lookup_first: bool = False
    name: str | None = None  # a label for reports; changes nothing
    blend: BlendEntry | None = None
    fallback_confidence: Literal["top_gap_logistic_v1"] | None = None  # replay only
    category_rerank: Literal["top5_neighbour_logit_v1", "qwen3_4b_fp16_v1"] | None = (
        None  # replay only
    )
    rerank_confidence: Literal["evidence_logistic_v1"] | None = None  # replay only
    category_intelligence: Literal["frozen_cosine_v1"] | None = None  # replay only
    category_definitions: dict[str, str] | None = None  # replay only
    rerank_history: Literal["rolling_logit_v1"] | None = None  # replay only
    agreement: Literal["top1_v1"] | None = None  # replay only
    companion: MemberEntry | None = None  # replay only

    @property
    def experiments(self) -> bool:
        return self.category_intelligence is not None or self.rerank_history is not None

    @model_validator(mode="after")
    def _one_mode(self) -> "RunEntry":
        if self.rerank_confidence is not None and self.category_rerank != "qwen3_4b_fp16_v1":
            msg = "rerank_confidence needs category_rerank: qwen3_4b_fp16_v1."
            raise ValueError(msg)
        if self.fallback_confidence is not None and self.category_rerank is not None:
            msg = "Set fallback_confidence or category_rerank, not both."
            raise ValueError(msg)
        if self.experiments and (self.fallback_confidence or self.category_rerank):
            msg = "The replay experiment options cannot use fallback_confidence or category_rerank."
            raise ValueError(msg)
        if self.category_definitions is not None and (
            self.category_intelligence is None
            or any(not definition.strip() for definition in self.category_definitions.values())
        ):
            msg = "Supply non-empty category definitions with category_intelligence."
            raise ValueError(msg)
        if (self.agreement is None) != (self.companion is None):
            msg = "Set agreement and companion together."
            raise ValueError(msg)
        others = (self.blend, self.fallback_confidence, self.category_rerank)
        if self.agreement and (self.experiments or any(item is not None for item in others)):
            msg = "agreement cannot use blend or another replay option."
            raise ValueError(msg)
        return self


class _Batch(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    runs: list[RunEntry] = Field(min_length=1, max_length=50)


class BatchRun(BaseModel):
    index: int  # the place of the run in the file, from 1
    asked_rung: str
    state: Literal["succeeded", "failed"]
    run_id: str | None  # none for a failed run
    error_code: str | None
    served: RungDev | None  # the dev result of the serving rung
    improve: Improve | None = None


class RunBatchResult(BaseModel):
    task: str
    n_failed: int
    runs: list[BatchRun]


def _param(key: str, value: bool | int | str) -> str:
    return f"{key}={str(value).lower() if isinstance(value, bool) else value}"


def entry_request(
    entry: RunEntry, project: Path | None, task: str, dataset: list[str]
) -> RunStartRequest:
    """The `run start` request of one entry."""
    blend = entry.blend
    return RunStartRequest(
        project=project,
        task=task,
        dataset=dataset,
        rung=entry.rung,
        backend=entry.backend,
        seed=entry.seed,
        param=[_param(key, value) for key, value in entry.params.items()],
        lookup_first=entry.lookup_first,
        blend_rung=None if blend is None else blend.rung,
        blend_backend=None if blend is None else blend.backend,
        blend_param=[]
        if blend is None
        else [_param(key, value) for key, value in blend.params.items()],
        blend_percent=50 if blend is None else blend.first_percent,
    )


def read_entries(project: Project, file: Path, *, replay: bool = False) -> list[RunEntry]:
    """Read a batch file. The whole file is checked before the first run starts."""
    try:
        store = project.protected().root
        with open_caller_file(file, project.root, store=store) as handle:
            document: object = yaml.safe_load(handle.read().decode("utf-8"))
        entries = _Batch.model_validate(document).runs
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError):
        raise SubledgerError(
            ErrorCode.E_VALIDATION,
            "The batch file could not be read as a list of 1 to 50 runs.",
            "Write `runs:` with items of rung, backend, seed, params, lookup_first, "
            "name and blend.",
        ) from None
    if not replay and any(
        is_embedding_benchmark(item.rung, item.params)
        for entry in entries
        for item in (entry, entry.blend, entry.companion)
        if item is not None
    ):
        raise SubledgerError(ErrorCode.E_VALIDATION, "The embedding benchmark is only for replay.")
    if not replay and any(entry.model_fields_set.intersection(REPLAY_ONLY) for entry in entries):
        message = "fallback_confidence and category_rerank are only for replay."
        if any(entry.model_fields_set.intersection(EXPERIMENT_OPTIONS) for entry in entries):
            message = "The category evidence and historical rerank options are only for replay."
        if any(entry.model_fields_set.intersection(AGREEMENT_OPTIONS) for entry in entries):
            message = "agreement and companion are only for replay."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    return entries


def run_batch(request: RunBatchRequest) -> OpResult[BaseModel]:
    """`run.batch`: returns `RunBatchResult`. A run that fails does not stop the next one."""
    project = open_project(request.project)
    load_task(project, request.task)
    runs: list[BatchRun] = []
    for index, entry in enumerate(read_entries(project, request.file), start=1):
        run_id: str | None = None
        served: RungDev | None = None
        code: str | None = None
        improve: Improve | None = None
        try:
            result = start_run(entry_request(entry, request.project, request.task, request.dataset))
            run_id = result.run_id
            if isinstance(result.data, RunStartResult):
                served = result.data.rungs[-1]
                improve = result.data.improve
        except OpFailure as err:
            code = err.errors[0].code
        except SubledgerError as err:
            code = err.code.value
        except Exception:  # noqa: BLE001 - its text may hold row content, so only a code is kept
            code = ErrorCode.E_INTERNAL.value
        runs.append(
            BatchRun(
                index=index,
                asked_rung=entry.rung,
                state="failed" if code else "succeeded",
                run_id=run_id,
                error_code=code,
                served=served,
                improve=improve,
            )
        )
    failed = [run for run in runs if run.error_code is not None]
    data = RunBatchResult(task=request.task, n_failed=len(failed), runs=runs)
    if failed:
        error = ErrorItem(
            code=ErrorCode(str(failed[0].error_code)),
            message=f"{len(failed)} of {len(runs)} run(s) failed.",
            hint="Read error_code of each run in the result. The other runs are complete.",
        )
        raise OpFailure([error], data)
    return OpResult(data=data)
