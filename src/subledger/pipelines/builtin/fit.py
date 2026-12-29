"""`fit.threshold@1`: the accept threshold, fitted on dev under the error limit of the task."""

import json
from collections.abc import Mapping
from typing import Final

from pydantic import BaseModel

from subledger.backends.links import LinkCase, LinkOutput, parse_link_output
from subledger.backends.local_cpu.match_eval import link_case, link_decision
from subledger.backends.local_cpu.matching import case_records
from subledger.backends.threshold import Decision, decide, select_threshold
from subledger.pipelines.types import (
    LINKS,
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
    if context.shape is Shape.MATCH:
        return _link_threshold(context, output, expect(inputs, "dev", Table))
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


def _link_threshold(context: BlockContext, output: Table, dev: Table) -> dict[str, object]:
    """The Match path: `select_link_threshold` on the dev cases only."""
    cases = {record.row_id: record for record in dev.records}
    scored: list[tuple[LinkCase, LinkOutput]] = []
    for record in output.records:
        case = cases[record.row_id]
        links = json.loads(case.label or "[]")
        inputs = dict(case.values)
        ids = [str(item["record_id"]) for item in case_records(inputs)]
        scored.append(
            (
                link_case(record.row_id, inputs, links, context.unit_fields),
                parse_link_output(record.values, ids),
            )
        )
    decision = link_decision(scored, context.max_accepted_error)
    correct = decision.dev_accepted - decision.dev_errors
    return {"threshold": ThresholdValue(decision, correct)}


BLOCKS: Final = (
    Block(
        BlockDescriptor(
            name="fit.threshold",
            version=1,
            summary="Fit the accept threshold on the dev rows under the error limit of the task.",
            shapes=[Shape.CLASSIFY, Shape.MATCH],
            inputs={
                "output": Port(accepts=[PREDICTIONS, LINKS], use="tune"),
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
