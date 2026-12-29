"""`rows.select@1`: the visible train and dev rows of the named datasets."""

from collections.abc import Mapping
from typing import Annotated, Final

from pydantic import BaseModel, ConfigDict, Field

from subledger.pipelines.types import ROWS, Block, BlockContext, BlockDescriptor
from subledger.shapes.enums import Shape

__all__ = ["BLOCKS", "SelectConfig"]


class SelectConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    datasets: list[Annotated[str, Field(pattern=r"^ds_[0-9a-f]{16}$")]] = Field(min_length=1)


def _select(
    context: BlockContext, _config: BaseModel, _inputs: Mapping[str, object]
) -> dict[str, object]:
    # `api` has opened the datasets of the config and passed their rows in.
    return {"rows": context.rows}


BLOCKS: Final = (
    Block(
        BlockDescriptor(
            name="rows.select",
            version=1,
            summary="The visible train and dev rows or cases of the named datasets.",
            shapes=[Shape.CLASSIFY, Shape.MATCH],
            inputs={},
            outputs={"rows": ROWS},
            config_model=SelectConfig,
            phase="source",
            runs_as="inline",
            determinism="exact",
            whole_batch=False,
            source="builtin",
        ),
        run=_select,
    ),
)
