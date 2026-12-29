"""`apply.classifier@1`: a model labels each row. The chain runs this same function."""

from collections.abc import Mapping, Sequence
from typing import Final

from pydantic import BaseModel

from subledger.backends.base import Predictor
from subledger.core.types import JsonValue
from subledger.pipelines.types import (
    MODEL,
    PREDICTIONS,
    ROWS,
    Block,
    BlockDescriptor,
    NoConfig,
    Port,
)
from subledger.shapes.enums import Shape

__all__ = ["BLOCKS"]


def _classify(
    _config: BaseModel,
    models: Mapping[str, Predictor],
    table: Sequence[Mapping[str, JsonValue]],
) -> list[dict[str, JsonValue]]:
    return models["model"].predict(table)


BLOCKS: Final = (
    Block(
        BlockDescriptor(
            name="apply.classifier",
            version=1,
            summary="Label each row with a trained classifier.",
            shapes=[Shape.CLASSIFY],
            inputs={
                "rows": Port(accepts=[ROWS], use="apply"),
                "model": Port(accepts=[MODEL], use="apply"),
            },
            outputs={"predictions": PREDICTIONS},
            config_model=NoConfig,
            phase="apply",
            runs_as="inline",
            determinism="exact",
            whole_batch=False,
            source="builtin",
        ),
        apply=_classify,
    ),
)
