"""The steps and the rule of a chain that uses the model of another task (SPEC-015 section 1.10).

`apply.label_records@1` and `rows.keep_labels@1` are pure functions of a table of cases. Both keep
every case. The model sees record fields only, never a link, a label or an id.

`check_v13` is rule V13 over plain facts. The caller gathers them; this module reads no project.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from typing import Annotated, Final

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from subledger.backends.base import Predictor
from subledger.backends.local_cpu.matching import case_records
from subledger.core.types import JsonValue
from subledger.pipelines.types import (
    LABELLED_ROWS,
    MODEL,
    ROWS,
    Block,
    BlockContext,
    BlockDescriptor,
    NoConfig,
    Port,
)
from subledger.shapes.enums import Shape

__all__ = [
    "BLOCKS",
    "FromTaskConfig",
    "KeepLabelsConfig",
    "ScoredFacts",
    "UpstreamFacts",
    "V13Fault",
    "check_v13",
]

_BASIS_POINTS: Final = 10_000


class KeepLabelsConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    labels: list[str] = Field(min_length=1)
    min_confidence_bp: Annotated[StrictInt, Field(ge=0, le=_BASIS_POINTS)] = 0


class FromTaskConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    task: str = Field(pattern=r"^[a-z][a-z0-9-]{1,62}$")  # as `UpstreamRun.task`
    run: str = Field(pattern=r"^run_[0-9a-f]{16}$")


def _from_task(
    context: BlockContext, _config: BaseModel, _inputs: Mapping[str, object]
) -> dict[str, object]:
    assert context.upstream is not None  # noqa: S101 - `api` opens it for every such step
    return {"model": context.upstream}


class _Predicted(BaseModel):
    label: str
    confidence: float


class _Labelled(BaseModel):
    predicted: dict[str, _Predicted]  # record_id to what the model said


def _label_records(
    _config: BaseModel,
    models: Mapping[str, Predictor],
    table: Sequence[Mapping[str, JsonValue]],
) -> list[dict[str, JsonValue]]:
    labelled: list[dict[str, JsonValue]] = []
    for case in table:
        records = case_records(case)
        inputs = [{k: v for k, v in record.items() if k != "record_id"} for record in records]
        found = models["model"].predict(inputs) if inputs else []
        predicted: dict[str, JsonValue] = {
            str(record["record_id"]): {"label": out["label"], "confidence": out["confidence"]}
            for record, out in zip(records, found, strict=True)
        }
        labelled.append({**case, "predicted": predicted})
    return labelled


def _keep_labels(
    config: BaseModel,
    _models: Mapping[str, Predictor],
    table: Sequence[Mapping[str, JsonValue]],
) -> list[dict[str, JsonValue]]:
    assert isinstance(config, KeepLabelsConfig)  # noqa: S101 - the checker or the chain made it
    wanted = frozenset(config.labels)  # exact text: no case folding, no trimming
    # Divide the limit, so that a confidence at the limit is kept: 0.57 * 10000 is below 5700.
    floor = config.min_confidence_bp / _BASIS_POINTS
    kept: list[dict[str, JsonValue]] = []
    for case in table:
        predicted = _Labelled.model_validate({"predicted": case.get("predicted")}).predicted
        records: list[JsonValue] = [
            record
            for record in case_records(case)
            if (found := predicted[str(record["record_id"])]).label in wanted
            and found.confidence >= floor
        ]
        rest = {k: v for k, v in case.items() if k != "predicted"}
        kept.append({**rest, "records": records})
    return kept


BLOCKS: Final = (
    Block(
        BlockDescriptor(
            name="apply.label_records",
            version=1,
            summary="Give each record of a case the label of another task's model.",
            shapes=[Shape.MATCH],
            inputs={
                "rows": Port(accepts=[ROWS], use="apply"),
                "model": Port(accepts=[MODEL], use="apply"),
            },
            outputs={"rows": LABELLED_ROWS},
            config_model=NoConfig,
            phase="apply",
            runs_as="inline",
            determinism="exact",
            whole_batch=False,
            source="builtin",
        ),
        apply=_label_records,
    ),
    Block(
        BlockDescriptor(
            name="rows.keep_labels",
            version=1,
            summary="Keep the records of each case whose label and confidence pass.",
            shapes=[Shape.MATCH],
            inputs={"rows": Port(accepts=[LABELLED_ROWS], use="apply")},
            outputs={"rows": ROWS},
            config_model=KeepLabelsConfig,
            phase="apply",
            runs_as="inline",
            determinism="exact",
            whole_batch=False,
            source="builtin",
        ),
        apply=_keep_labels,
    ),
    Block(
        BlockDescriptor(
            name="model.from_task",
            version=1,
            summary="Use the model of a run of another task.",
            shapes=[Shape.MATCH],
            inputs={},
            outputs={"model": MODEL},
            config_model=FromTaskConfig,
            phase="source",
            runs_as="inline",
            determinism="exact",
            whole_batch=False,
            source="builtin",
        ),
        run=_from_task,
    ),
)


@dataclass(frozen=True, slots=True)
class UpstreamFacts:
    """What V13 needs of the run that `model.from_task` names, and of its task."""

    shape: Shape
    succeeded: bool
    replay: bool
    run_spec_hash: str
    spec_hash: str  # of the task as it is now
    frozen_spec_hash: str | None  # None: no locked holdout
    split_method: str | None  # of the locked holdout
    # Used for the check only. It is never returned, printed or logged.
    first_holdout_day: date | None = field(repr=False)
    read_fields: Mapping[str, str]  # each field the model reads, with its type
    artifact_fault: str | None = None  # why a chain cannot hold the served artifact


@dataclass(frozen=True, slots=True)
class ScoredFacts:
    """What V13 needs of the task that is scored."""

    record_fields: Mapping[str, str]  # name to type
    spec_hash: str  # of the task as it is now
    frozen_spec_hash: str | None
    split_method: str | None
    days: Sequence[date | None]  # one for each train and dev record


@dataclass(frozen=True, slots=True)
class V13Fault:
    text: str
    expected: str | None = None
    actual: str | None = None


_NO_RUN: Final = V13Fault("model.from_task needs a run of the task it names, in this project.")
# One fault for the lock, the split method and every date, so that none of them can be told
# apart and no date or count of either task leaves here.
_DATES: Final = V13Fault(
    "model.from_task needs both tasks to hold a locked holdout with a time split, and every "
    "train and dev record of this task to be dated before the holdout of the upstream task."
)


def _dates_fail(upstream: UpstreamFacts, scored: ScoredFacts) -> bool:
    first = upstream.first_holdout_day
    return (
        upstream.split_method != "time"
        or scored.split_method != "time"
        or first is None
        # A changed spec may name another date field than the one the holdout was cut by.
        or scored.spec_hash != scored.frozen_spec_hash
        or any(day is None or day >= first for day in scored.days)
    )


def check_v13(upstream: UpstreamFacts | None, scored: ScoredFacts) -> tuple[V13Fault, ...]:
    """Every fault that refuses `model.from_task`. `upstream` is None when there is no such run."""
    if upstream is None:
        return (_NO_RUN,)
    faults: list[V13Fault] = []
    if upstream.shape is not Shape.CLASSIFY:
        faults.append(
            V13Fault(
                "model.from_task takes a run of a Classify task.",
                expected=Shape.CLASSIFY.value,
                actual=upstream.shape.value,
            )
        )
    if not upstream.succeeded:
        faults.append(V13Fault("The upstream run did not succeed."))
    if upstream.replay:
        faults.append(V13Fault("The upstream run is a replay run."))
    if upstream.artifact_fault is not None:
        faults.append(
            V13Fault(
                f"A chain cannot hold the model of the upstream run: it {upstream.artifact_fault}.",
                expected="one built-in model that keeps all its files in one folder",
                actual=upstream.artifact_fault,
            )
        )
    frozen = upstream.frozen_spec_hash
    if frozen is not None and not upstream.run_spec_hash == upstream.spec_hash == frozen:
        faults.append(
            V13Fault("The upstream run was not made from the frozen spec of its task as it is now.")
        )
    for name, kind in sorted(upstream.read_fields.items()):
        found = scored.record_fields.get(name)
        if found != kind:
            faults.append(
                V13Fault(
                    f"The upstream model reads the field {name!r}.",
                    expected="a record field of the same name and type",
                    actual="no such record field" if found is None else "another type",
                )
            )
    if _dates_fail(upstream, scored):
        faults.append(_DATES)
    return tuple(faults)
