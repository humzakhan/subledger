"""The target check of a finished run, for `run start`, `run batch` and `improve diagnose`."""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Final

from pydantic import BaseModel, JsonValue

from subledger.api.context import bound_controls, load_task, open_project, run_of_task
from subledger.api.improving_replay import replay_advice
from subledger.api.models import RunStartRequest
from subledger.backends.predictions import DEV_PREDICTIONS_FILE, read_dev_predictions
from subledger.backends.rows import read_rows
from subledger.backends.threshold import decide
from subledger.core.errors import WARNING_CODES, ErrorCode, SubledgerError, WarningItem
from subledger.core.operation import OpResult
from subledger.core.privacy import PrivacyClass
from subledger.improve.diagnose import RunFacts, diagnose
from subledger.improve.models import Improve
from subledger.improve.symptoms import DevRow
from subledger.planner import RunSummary, method_of
from subledger.planner.plan import plateaued
from subledger.scoring.models import DevMetrics
from subledger.shapes.classify import payee_key
from subledger.shapes.descriptors import ShapeDescriptor
from subledger.shapes.registry import require_implemented
from subledger.storage.project import Project
from subledger.storage.runs import RunRecord, RunStore
from subledger.taskspec.loader import spec_hash
from subledger.taskspec.models import TaskSpec
from subledger.taskspec.schemas import MONEY_REF

__all__ = ["ImproveDiagnoseRequest", "checked_improve", "diagnose_run"]

# Must be a member of `WARNING_CODES`, or `WarningItem` refuses it.
_FAILED: Final = "improve_check_failed"
_FAILED_MESSAGE: Final = "The target check failed. The run itself is complete."


class ImproveDiagnoseRequest(BaseModel, extra="forbid", frozen=True):
    project: Path | None = None
    task: str
    run: str
    entry: str | None = None  # a replay run only; default: its reference entry


class _DevDocument(BaseModel):
    rungs: list[DevMetrics]


def _rungs(run_dir: Path) -> list[DevMetrics]:
    return _DevDocument.model_validate_json((run_dir / "dev_metrics.json").read_bytes()).rungs


def _rung_order(
    descriptor: ShapeDescriptor, config: Mapping[str, JsonValue]
) -> tuple[int, str] | None:
    """The ladder order and method of the model of a run; none for a run of baselines only."""
    base = config.get("base_model")
    for rung in descriptor.ladder:
        method = method_of(descriptor, rung)
        if base in (rung.model_ref, method) and rung.model_ref is not None:
            return rung.order, method
    return None


def _plateau(project: Project, spec: TaskSpec, record: RunRecord) -> bool:
    """Whether the runs up to this one stopped gaining. Later runs do not count."""
    descriptor = require_implemented(spec.shape)
    primary = spec.metric.primary
    history: list[RunSummary] = []
    for item in RunStore(project).list(spec.name):
        path = item.run_dir / "dev_metrics.json"
        found = _rung_order(descriptor, item.config)
        same_spec = item.config.get("task_spec_hash") == record.config.get("task_spec_hash")
        if same_spec and found is not None and path.is_file():
            served = item.config.get("serving_rung")
            history.extend(
                RunSummary(
                    run_id=item.run_id,
                    rung_order=found[0],
                    primary_metric=primary,
                    dev_primary=rung.metrics[primary].value,
                    cost_micro_usd=0,
                )
                for rung in _rungs(item.run_dir)
                if rung.rung == served and primary in rung.metrics
            )
        if item.run_id == record.run_id:
            break
    return plateaued(history)


def _input_fields(spec: TaskSpec) -> tuple[list[str], list[str]]:
    """The input fields of type money and of type date."""
    properties = spec.input_schema.get("properties")
    fields = properties if isinstance(properties, dict) else {}
    money = [n for n, p in fields.items() if isinstance(p, dict) and p.get("$ref") == MONEY_REF]
    dates = [n for n, p in fields.items() if isinstance(p, dict) and p.get("format") == "date"]
    return money, dates


def _facts(project: Project, spec: TaskSpec, record: RunRecord) -> RunFacts:
    config = record.config
    if config.get("task_spec_hash") != spec_hash(spec) or config.get("purpose") is not None:
        raise SubledgerError(ErrorCode.E_VALIDATION, "This run cannot be checked.")
    served = str(config["serving_rung"])
    rungs = _rungs(record.run_dir)
    threshold = next(item.threshold for item in rungs if item.rung == served)
    label_field = str(spec.shape_config["label_field"])
    payee_field = str(spec.shape_config["payee_field"])
    labels = [str(label) for label in json.loads(json.dumps(spec.shape_config["labels"]))]

    def key(value: JsonValue) -> str:
        return payee_key(value) if isinstance(value, str) else ""

    inputs = record.run_dir / "inputs"
    train = read_rows(inputs / "train.parquet", label_field, labels)
    truths = {row.row_id: row for row in read_rows(inputs / "dev.parquet", label_field, labels)}
    predictions = read_dev_predictions(record.run_dir / "artifacts" / served / DEV_PREDICTIONS_FILE)
    if {p.row_id for p in predictions} != truths.keys():
        raise SubledgerError(ErrorCode.E_VALIDATION, "Dev predictions and dev rows do not match.")
    dev = [
        DevRow(
            key=key(truths[p.row_id].inputs.get(payee_field)),
            truth=truths[p.row_id].label,
            predicted=p.label,
            filed=decide(p.confidence, threshold),
        )
        for p in predictions
    ]
    train_labels: dict[str, int] = {}
    for row in train:
        train_labels[row.label] = train_labels.get(row.label, 0) + 1
    found = _rung_order(require_implemented(spec.shape), config)
    params = config.get("params")
    dataset_ids = config["dataset_ids"]
    money, dates = _input_fields(spec)
    assert isinstance(dataset_ids, list)  # noqa: S101 - written by `run start`
    return RunFacts(
        task=spec.name,
        dataset_ids=[str(item) for item in dataset_ids],
        gate=spec.gate,
        primary=spec.metric.primary,
        rungs=rungs,
        served=served,
        model=served if found is None else found[1],
        ladder_model=found is not None,
        params=params if isinstance(params, dict) else {},
        lookup_first=served == "lookup_first",
        blend="blend" in config,
        money_fields=money,
        date_fields=dates,
        dev=dev,
        train_keys=frozenset(key(row.inputs.get(payee_field)) for row in train) - {""},
        train_labels=train_labels,
        plateau=_plateau(project, spec, record),
    )


def _check_calls(result: Improve) -> Improve:
    """Refuse a call that its request model does not accept (REQ-018-09).

    A `replay.run` call has no `file`: the caller adds it, so only its other names are checked.
    """
    for option in result.options:
        if option.call is None:
            continue
        arguments = option.call["arguments"]
        assert isinstance(arguments, dict)  # noqa: S101 - built by `diagnose`
        if option.call["operation"] == "run.start":
            RunStartRequest.model_validate(arguments)
        elif set(arguments) != {"task", "dataset"}:
            raise SubledgerError(ErrorCode.E_VALIDATION, "A call of the menu is not valid.")
    return result


def _without_class_names(result: Improve, spec: TaskSpec, record: RunRecord) -> Improve:
    """Drop every class name for a `local_only` run or task (REQ-013-35, REQ-013-31).

    The stricter class counts: the one the run was trained under, or that of the task now.
    """
    classes = (spec.privacy.privacy_class.value, record.config.get("privacy_class"))
    if PrivacyClass.LOCAL_ONLY.value not in classes:
        return result
    symptoms = [
        item.model_copy(
            update={
                "measured": {
                    name: value
                    for name, value in item.measured.items()
                    if not name.startswith("label_")
                }
            }
        )
        for item in result.symptoms
    ]
    return result.model_copy(update={"symptoms": symptoms})


def checked_improve(
    project: Project, spec: TaskSpec, record: RunRecord
) -> tuple[Improve | None, list[WarningItem]]:
    """The check of a run, or none and a warning when the check itself fails (REQ-018-10)."""
    try:
        result = _check_calls(diagnose(_facts(project, spec, record)))
        return _without_class_names(result, spec, record), []
    except Exception:  # noqa: BLE001 - its text may hold row content, so only a code is kept
        # An unregistered code must not turn this fault into a failed run.
        if _FAILED not in WARNING_CODES:
            return None, []
        return None, [WarningItem(code=_FAILED, message=_FAILED_MESSAGE)]


def diagnose_run(request: ImproveDiagnoseRequest) -> OpResult[BaseModel]:
    """`improve.diagnose`: the same `Improve` for a finished run, or advice for a replay.

    Trains nothing.
    """
    project = open_project(request.project)
    spec = load_task(project, request.task)
    require_implemented(spec.shape)  # a Match run has no label and no ladder to diagnose
    bound_controls(project, spec)
    record = run_of_task(project, spec.name, request.run)
    if record.config.get("purpose") == "replay":
        advice = replay_advice(project, spec, record, request.entry)
        return OpResult[BaseModel](data=advice, run_id=record.run_id)
    if request.entry is not None:
        raise SubledgerError(ErrorCode.E_VALIDATION, "--entry is only for a replay run.")
    result, _ = checked_improve(project, spec, record)
    if result is None:
        raise SubledgerError(ErrorCode.E_VALIDATION, "The target check failed for this run.")
    return OpResult[BaseModel](data=result, run_id=record.run_id)
