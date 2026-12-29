"""`fit.threshold@1`: the accept threshold, fitted on dev under the error limit of the task."""

from collections.abc import Mapping
from typing import Final

from pydantic import BaseModel

from subledger.backends.threshold import Decision, decide, select_threshold
from subledger.pipelines.types import (
    PREDICTIONS,
    ROWS,
    THRESHOLD,
    Block,
    BlockContext,
    BlockDescriptor,
    NoConfig,
    Port,
    Table,
    ThresholdValue,
    expect,
)
from subledger.shapes.enums import Shape

__all__ = ["BLOCKS"]


def _threshold(
    context: BlockContext, _config: BaseModel, inputs: Mapping[str, object]
) -> dict[str, object]:
    output = expect(inputs, "output", Table)
    truth = {record.row_id: record.label for record in expect(inputs, "dev", Table).records}
    pairs: list[tuple[float, bool]] = []
    for record in output.records:
        confidence = record.values["confidence"]
        assert isinstance(confidence, float | int)  # noqa: S101 - the Predictor contract
        pairs.append((float(confidence), record.values["label"] == truth[record.row_id]))
    threshold = select_threshold(pairs, context.max_accepted_error)
    accepted = [correct for confidence, correct in pairs if decide(confidence, threshold)]
    decision = Decision(
        threshold=threshold,
        max_accepted_error=context.max_accepted_error,
        n_dev=len(pairs),
        dev_accepted=len(accepted),
        dev_errors=accepted.count(False),
    )
    return {"threshold": ThresholdValue(decision, sum(correct for _, correct in pairs))}


BLOCKS: Final = (
    Block(
        BlockDescriptor(
            name="fit.threshold",
            version=1,
            summary="Fit the accept threshold on the dev rows under the error limit of the task.",
            shapes=[Shape.CLASSIFY],
            inputs={
                "output": Port(accepts=[PREDICTIONS], use="tune"),
                "dev": Port(accepts=[ROWS], use="tune"),
            },
            outputs={"threshold": THRESHOLD},
            config_model=NoConfig,
            phase="fit",
            runs_as="inline",
            determinism="exact",
            whole_batch=False,
            source="builtin",
        ),
        run=_threshold,
    ),
)
