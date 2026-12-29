"""The conformance suite of a block (SPEC-015 section 1.9). All inputs are synthetic."""

from collections.abc import Mapping, Sequence
from dataclasses import replace
from itertools import count
from typing import Final

import pytest
from pydantic import BaseModel, ConfigDict

from subledger.backends.base import ArtifactManifest, Predictor
from subledger.core.types import JsonValue
from subledger.pipelines.conformance import Example, check_block
from subledger.pipelines.registry import BUILTIN_BLOCKS
from subledger.pipelines.types import PREDICTIONS, Block, Port
from subledger.testing.fake_block import SOFTEN, SoftenConfig


class _Model:
    """Answers every row, as a classifier or as a pair model."""

    def __init__(self) -> None:
        self.manifest = ArtifactManifest(
            format_version=1,
            files=[],
            base_model="synthetic",
            method="synthetic",
            adapter_format="json",
            predictor="synthetic",
            label_field="category",
            labels=["yes", "no"],
            trained_on={},
        )

    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]:
        return [{"label": "yes", "confidence": 0.75} for _ in inputs]


_MODELS: Final[Mapping[str, Predictor]] = {"model": _Model()}


def _money(minor: int) -> dict[str, JsonValue]:
    return {"amount_minor": minor, "currency": "USD"}


_PAIR: Final[dict[str, JsonValue]] = {
    "first": "a",
    "second": "b",
    "first_is_out": True,
    "first_text": "memo: synthetic",
    "second_text": "memo: synthetic",
    "features": {"gap_days": 1},
    "held": False,
}
_CASE: Final[dict[str, JsonValue]] = {
    "records": [
        {"record_id": "a", "date": "2025-01-01", "amount": _money(-1000)},
        {"record_id": "b", "date": "2025-01-02", "amount": _money(1000)},
    ]
}
_EXAMPLES: Final = {
    "apply.classifier@1": Example(rows=[{"description": "synthetic"}], models=_MODELS),
    "pairs.exact_amount@1": Example(
        rows=[_CASE],
        shape_config={
            "amount_field": "amount",
            "date_field": "date",
            "text_fields": [],
        },
    ),
    "score.date_gap@1": Example(rows=[{"window_days": 5, "pairs": [_PAIR]}]),
    "score.pairs@1": Example(rows=[{"window_days": 5, "pairs": [_PAIR]}], models=_MODELS),
    "assign.one_to_one@1": Example(
        rows=[{"pairs": [{"first": "a", "second": "b", "score": 0.9, "held": False}]}]
    ),
}
_SOFTEN_EXAMPLE: Final = Example(rows=[{"label": "yes", "confidence": 0.8}])


class _Open(SoftenConfig):
    model_config = ConfigDict(extra="ignore")


def _with(**update: object) -> Block:
    return replace(SOFTEN, descriptor=SOFTEN.descriptor.model_copy(update=update))


def _gives(confidence: float) -> Block:
    def apply(
        _config: BaseModel,
        _models: Mapping[str, Predictor],
        table: Sequence[Mapping[str, JsonValue]],
    ) -> list[dict[str, JsonValue]]:
        return [{"label": "yes", "confidence": confidence} for _ in table]

    return replace(SOFTEN, apply=apply)


def _unsteady() -> Block:
    calls = count()

    def apply(
        _config: BaseModel,
        _models: Mapping[str, Predictor],
        table: Sequence[Mapping[str, JsonValue]],
    ) -> list[dict[str, JsonValue]]:
        confidence = 1 / (2 + next(calls))
        return [{"label": "yes", "confidence": confidence} for _ in table]

    return replace(SOFTEN, apply=apply)


def _raising() -> Block:
    def apply(
        _config: BaseModel,
        _models: Mapping[str, Predictor],
        table: Sequence[Mapping[str, JsonValue]],
    ) -> list[dict[str, JsonValue]]:
        return [{"label": str(row["absent"])} for row in table]

    return replace(SOFTEN, apply=apply)


_BROKEN: Final = {
    "descriptor": _with(name="nodots"),
    "config": _with(config_model=_Open),
    "no_label": _with(inputs={"predictions": Port(accepts=[PREDICTIONS], use="fit")}),
    "example": _raising(),
    "deterministic": _unsteady(),
    "output_type": _gives(2.0),
}


@pytest.mark.parametrize("check", list(_BROKEN))
def test_req_015_44_suite_passes_and_fails(check: str) -> None:
    """REQ-015-44: The conformance suite MUST pass every built-in `apply` block and MUST fail a
    block that breaks any one of its checks."""
    applying = {
        name: block for name, block in BUILTIN_BLOCKS.items() if block.descriptor.phase == "apply"
    }
    assert set(applying) <= set(_EXAMPLES)
    assert {name: check_block(block, _EXAMPLES[name]) for name, block in applying.items()} == {
        name: [] for name in applying
    }
    assert check_block(SOFTEN, _SOFTEN_EXAMPLE) == []

    assert check_block(_BROKEN[check], _SOFTEN_EXAMPLE) == [check]
