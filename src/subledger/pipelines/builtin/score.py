"""`score.date_gap@1` and `score.pairs@1`: a score from 0 to 1 for each pair."""

from collections.abc import Mapping, Sequence
from typing import Final

from pydantic import BaseModel

from subledger.backends.base import Predictor
from subledger.backends.local_cpu.matching import date_gap_score
from subledger.backends.pairs import pair_score
from subledger.core.ids import canonical_json
from subledger.core.types import JsonValue
from subledger.pipelines.builtin.pair_rows import model_row, pairs_of
from subledger.pipelines.types import (
    MODEL,
    PAIRS,
    SCORES,
    Block,
    BlockDescriptor,
    NoConfig,
    Port,
)
from subledger.shapes.enums import Shape

__all__ = ["BLOCKS"]


def _scored(item: Mapping[str, JsonValue], score: float) -> dict[str, JsonValue]:
    return {
        "first": item["first"],
        "second": item["second"],
        "score": score,
        "held": item["held"],
    }


def _date_gap(
    _config: BaseModel,
    _models: Mapping[str, Predictor],
    table: Sequence[Mapping[str, JsonValue]],
) -> list[dict[str, JsonValue]]:
    outputs: list[dict[str, JsonValue]] = []
    for case in table:
        window = case["window_days"]
        assert isinstance(window, int)  # noqa: S101 - written by the pair block
        scores: list[JsonValue] = []
        for item in pairs_of(case):
            features = item["features"]
            assert isinstance(features, dict)  # noqa: S101 - written by the pair block
            gap = features["gap_days"]
            assert isinstance(gap, int)  # noqa: S101 - written by the pair block
            scores.append(_scored(item, date_gap_score(gap, window)))
        outputs.append({"pairs": scores})
    return outputs


def _model_scores(
    _config: BaseModel,
    models: Mapping[str, Predictor],
    table: Sequence[Mapping[str, JsonValue]],
) -> list[dict[str, JsonValue]]:
    # Each distinct model input is scored once, in one fixed order: equal pairs get exactly
    # equal scores, and the order of the cases changes no batch.
    rows: dict[bytes, dict[str, JsonValue]] = {}
    for case in table:
        for item in pairs_of(case):
            row = model_row(item)
            rows[canonical_json(row)] = row
    keys = sorted(rows)
    found = models["model"].predict([rows[key] for key in keys]) if keys else []
    scores = {key: pair_score(output) for key, output in zip(keys, found, strict=True)}
    return [
        {
            "pairs": [
                _scored(item, scores[canonical_json(model_row(item))]) for item in pairs_of(case)
            ]
        }
        for case in table
    ]


BLOCKS: Final = (
    Block(
        BlockDescriptor(
            name="score.date_gap",
            version=1,
            summary="Score each pair by its date gap: nearer is higher.",
            shapes=[Shape.MATCH],
            inputs={"pairs": Port(accepts=[PAIRS], use="apply")},
            outputs={"scores": SCORES},
            config_model=NoConfig,
            phase="apply",
            runs_as="inline",
            determinism="exact",
            whole_batch=False,
            source="builtin",
        ),
        apply=_date_gap,
    ),
    Block(
        BlockDescriptor(
            name="score.pairs",
            version=1,
            summary="Score each pair with a trained pair model.",
            shapes=[Shape.MATCH],
            inputs={
                "pairs": Port(accepts=[PAIRS], use="apply"),
                "model": Port(accepts=[MODEL], use="apply"),
            },
            outputs={"scores": SCORES},
            config_model=NoConfig,
            phase="apply",
            runs_as="inline",
            determinism="exact",
            whole_batch=False,
            source="builtin",
        ),
        apply=_model_scores,
    ),
)
