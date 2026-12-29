"""`assign.one_to_one@1`: one-to-one links with a margin. The chain runs this same function."""

from collections.abc import Mapping, Sequence
from typing import Final

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from subledger.backends.base import Predictor
from subledger.backends.local_cpu.matching import ScoredPair, assign_one_to_one, links_output
from subledger.core.types import JsonValue
from subledger.pipelines.builtin.pair_rows import pairs_of
from subledger.pipelines.types import LINKS, SCORES, Block, BlockDescriptor, Port
from subledger.shapes.enums import Shape

__all__ = ["BLOCKS", "AssignConfig"]


class AssignConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    min_margin_bp: StrictInt = Field(default=500, ge=1, le=10_000)


def _assign(
    config: BaseModel,
    _models: Mapping[str, Predictor],
    table: Sequence[Mapping[str, JsonValue]],
) -> list[dict[str, JsonValue]]:
    assert isinstance(config, AssignConfig)  # noqa: S101 - the config model of this block
    outputs: list[dict[str, JsonValue]] = []
    for case in table:
        scored: list[ScoredPair] = []
        for item in pairs_of(case):
            score = item["score"]
            assert isinstance(score, float | int)  # noqa: S101 - written by a score block
            scored.append(
                ScoredPair(
                    str(item["first"]), str(item["second"]), float(score), bool(item["held"])
                )
            )
        links = assign_one_to_one(scored, config.min_margin_bp)
        outputs.append(links_output(links, [(p.first, p.second) for p in scored]))
    return outputs


BLOCKS: Final = (
    Block(
        BlockDescriptor(
            name="assign.one_to_one",
            version=1,
            summary="Link each record at most once; a tie or near tie goes to a person.",
            shapes=[Shape.MATCH],
            inputs={"scores": Port(accepts=[SCORES], use="apply")},
            outputs={"links": LINKS},
            config_model=AssignConfig,
            phase="apply",
            runs_as="inline",
            determinism="exact",
            whole_batch=False,
            source="builtin",
        ),
        apply=_assign,
    ),
)
