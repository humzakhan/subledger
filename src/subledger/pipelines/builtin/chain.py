"""`chain.freeze@1`: the frozen candidate."""

from collections.abc import Mapping
from typing import Final

from pydantic import BaseModel

from subledger.pipelines.chain import freeze_chain
from subledger.pipelines.types import (
    CHAIN,
    LINKS,
    MODELS,
    PREDICTIONS,
    THRESHOLD,
    Block,
    BlockContext,
    BlockDescriptor,
    ModelSet,
    NoConfig,
    Port,
    Table,
    ThresholdValue,
    expect,
)
from subledger.shapes.enums import Shape

__all__ = ["BLOCKS"]


def _freeze(
    context: BlockContext, _config: BaseModel, inputs: Mapping[str, object]
) -> dict[str, object]:
    chain = freeze_chain(
        context,
        expect(inputs, "output", Table),
        expect(inputs, "threshold", ThresholdValue),
        expect(inputs, "baselines", ModelSet),
    )
    return {"chain": chain}


BLOCKS: Final = (
    Block(
        BlockDescriptor(
            name="chain.freeze",
            version=1,
            summary="Freeze the steps that answer a new input, with their threshold, as one chain.",
            shapes=[Shape.CLASSIFY, Shape.MATCH],
            inputs={
                "output": Port(accepts=[PREDICTIONS, LINKS], use="apply"),
                "threshold": Port(accepts=[THRESHOLD], use="apply"),
                # Not `required`: rule V8, not V2, reports missing comparators.
                "baselines": Port(accepts=[MODELS], use="apply", required=False),
            },
            outputs={"chain": CHAIN},
            config_model=NoConfig,
            phase="freeze",
            runs_as="inline",
            determinism="exact",
            whole_batch=False,
            source="builtin",
        ),
        run=_freeze,
    ),
)
