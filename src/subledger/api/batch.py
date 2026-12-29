"""`run batch`: the runs of one file, one after another (REQ-013-46)."""

from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from subledger.api.context import load_task, open_project
from subledger.api.models import RunBatchRequest, RungDev, RunStartRequest, RunStartResult
from subledger.api.run import start_run
from subledger.core.errors import ErrorCode, ErrorItem, OpFailure, SubledgerError
from subledger.core.inputs import open_caller_file
from subledger.core.operation import OpResult

__all__ = ["RunBatchResult", "run_batch"]


class _Entry(BaseModel):
    """One run. The keys are the options of `run start`."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    rung: str = "tfidf_logreg"
    backend: str | None = None
    seed: int = 1337
    params: dict[str, bool | int | str] = {}
    lookup_first: bool = False


class _Batch(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    runs: list[_Entry] = Field(min_length=1, max_length=50)


class BatchRun(BaseModel):
    index: int  # the place of the run in the file, from 1
    asked_rung: str
    state: Literal["succeeded", "failed"]
    run_id: str | None  # none for a failed run
    error_code: str | None
    served: RungDev | None  # the dev result of the serving rung


class RunBatchResult(BaseModel):
    task: str
    n_failed: int
    runs: list[BatchRun]


def _param(key: str, value: bool | int | str) -> str:
    return f"{key}={str(value).lower() if isinstance(value, bool) else value}"


def _read(request: RunBatchRequest) -> list[_Entry]:
    """The whole file is checked before the first run starts."""
    project = open_project(request.project)
    load_task(project, request.task)
    try:
        store = project.protected().root
        with open_caller_file(request.file, project.root, store=store) as handle:
            document: object = yaml.safe_load(handle.read().decode("utf-8"))
        return _Batch.model_validate(document).runs
    except (OSError, UnicodeError, yaml.YAMLError, ValidationError):
        raise SubledgerError(
            ErrorCode.E_VALIDATION,
            "The batch file could not be read as a list of 1 to 50 runs.",
            "Write `runs:` with items of rung, backend, seed, params and lookup_first.",
        ) from None


def run_batch(request: RunBatchRequest) -> OpResult[BaseModel]:
    """`run.batch`: returns `RunBatchResult`. A run that fails does not stop the next one."""
    runs: list[BatchRun] = []
    for index, entry in enumerate(_read(request), start=1):
        run_id: str | None = None
        served: RungDev | None = None
        code: str | None = None
        try:
            result = start_run(
                RunStartRequest(
                    project=request.project,
                    task=request.task,
                    dataset=request.dataset,
                    rung=entry.rung,
                    backend=entry.backend,
                    seed=entry.seed,
                    param=[_param(key, value) for key, value in entry.params.items()],
                    lookup_first=entry.lookup_first,
                )
            )
            run_id = result.run_id
            if isinstance(result.data, RunStartResult):
                served = result.data.rungs[-1]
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
