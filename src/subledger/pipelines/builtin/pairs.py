"""`pairs.exact_amount@1`: the candidate pairs of each case. The chain runs this same function."""

from collections.abc import Mapping, Sequence
from typing import Final

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from subledger.backends.base import Predictor
from subledger.backends.local_cpu.matching import MatchFields, candidate_pairs, case_records
from subledger.core.types import JsonValue
from subledger.pipelines.types import PAIRS, ROWS, Block, BlockDescriptor, Port
from subledger.shapes.enums import Shape

__all__ = ["BLOCKS", "BoundPairsConfig", "PairsConfig"]


class PairsConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    window_days: StrictInt = Field(default=5, ge=0, le=366)
    max_per_record: StrictInt = Field(default=10, ge=1, le=1000)


class BoundPairsConfig(PairsConfig, MatchFields):
    """The config with the field names of the task, as the chain stores it."""


def _bind(config: BaseModel, shape_config: Mapping[str, JsonValue]) -> BaseModel:
    fields = {name: shape_config[name] for name in MatchFields.model_fields}
    return BoundPairsConfig.model_validate({**config.model_dump(), **fields})


def _pairs(
    config: BaseModel,
    _models: Mapping[str, Predictor],
    table: Sequence[Mapping[str, JsonValue]],
) -> list[dict[str, JsonValue]]:
    assert isinstance(config, BoundPairsConfig)  # noqa: S101 - `bind` or the chain made it
    fields = MatchFields(
        amount_field=config.amount_field,
        date_field=config.date_field,
        text_fields=config.text_fields,
    )
    outputs: list[dict[str, JsonValue]] = []
    for case in table:
        found = candidate_pairs(
            case_records(case), fields, config.window_days, config.max_per_record
        )
        outputs.append(
            {"window_days": config.window_days, "pairs": [p.model_dump() for p in found]}
        )
    return outputs


BLOCKS: Final = (
    Block(
        BlockDescriptor(
            name="pairs.exact_amount",
            version=1,
            summary="Pairs in one case with equal money, opposite signs and near dates.",
            shapes=[Shape.MATCH],
            inputs={"rows": Port(accepts=[ROWS], use="apply")},
            outputs={"pairs": PAIRS},
            config_model=PairsConfig,
            phase="apply",
            runs_as="inline",
            determinism="exact",
            whole_batch=False,
            source="builtin",
        ),
        apply=_pairs,
        bind=_bind,
        bound_model=BoundPairsConfig,
    ),
)
