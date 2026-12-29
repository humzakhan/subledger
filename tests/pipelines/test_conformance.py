"""The conformance suite of a block (SPEC-015 section 1.9). All inputs are synthetic."""

import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from itertools import count
from typing import Final

import pytest
from pydantic import BaseModel, ConfigDict, model_validator

from subledger.backends.base import ArtifactManifest, Predictor
from subledger.core.types import JsonValue
from subledger.pipelines.conformance import BUILTIN_PREFIXES, Example, check_block, output_fault
from subledger.pipelines.registry import BUILTIN_BLOCKS
from subledger.pipelines.types import PREDICTIONS, Block, Port
from subledger.testing.fake_block import SOFTEN, TRAIN, SoftenConfig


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
    "apply.label_records@1": Example(rows=[_CASE], models=_MODELS),
    "rows.keep_labels@1": Example(
        rows=[
            {
                **_CASE,
                "predicted": {
                    "a": {"label": "yes", "confidence": 0.75},
                    "b": {"label": "no", "confidence": 0.75},
                },
            }
        ],
        config={"labels": ["yes"]},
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


@pytest.mark.parametrize(
    "predicted",
    [
        {"a": {"label": "yes", "confidence": 0.5}},  # one record has none
        {"a": {"label": "yes", "confidence": 0.5}, "c": {"label": "yes", "confidence": 0.5}},
        {"a": {"label": "yes", "confidence": 0.5}, "b": {"label": "yes", "confidence": 1.5}},
        {"a": {"label": "yes", "confidence": 0.5}, "b": {"label": None, "confidence": 0.5}},
        None,
    ],
)
def test_req_015_44_labelled_rows_hold_one_prediction_for_each_record(predicted: object) -> None:
    """REQ-015-44: The conformance suite MUST fail a block that breaks any one of its checks: here
    the type of its output, for the cases that `apply.label_records@1` gives."""
    block = BUILTIN_BLOCKS["apply.label_records@1"]
    good = {name: {"label": "yes", "confidence": 0.5} for name in ("a", "b")}
    assert not output_fault(block, 1, [{**_CASE, "predicted": good}])
    assert output_fault(block, 1, [{**_CASE, "predicted": predicted}])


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


class _Needs(BaseModel):
    model_config = ConfigDict(extra="ignore")

    need: int


class _Brittle(BaseModel):
    model_config = ConfigDict(extra="forbid")

    percent: int = 90

    @model_validator(mode="before")
    @classmethod
    def read(cls, data: dict[str, object]) -> dict[str, object]:
        return {"percent": data["percent"]}  # KeyError for a step with no config


Apply = Callable[..., list[dict[str, JsonValue]]]


def _returns(*items: dict[str, JsonValue], kind: str = PREDICTIONS) -> Block:
    """An apply block of `kind` that gives `items`, one for each input row."""

    def apply(
        _config: BaseModel,
        _models: Mapping[str, Predictor],
        table: Sequence[Mapping[str, JsonValue]],
    ) -> list[dict[str, JsonValue]]:
        return [dict(item) for _ in table for item in items]

    return replace(_with(outputs={"predictions": kind}), apply=apply)


def _runs(run: Callable[..., dict[str, object]], **update: object) -> Block:
    return replace(TRAIN, descriptor=TRAIN.descriptor.model_copy(update=update), run=run)


def _mutates(
    _config: BaseModel, _models: Mapping[str, Predictor], table: Sequence[dict[str, JsonValue]]
) -> list[dict[str, JsonValue]]:
    for row in table:
        row["label"] = "no"
    return [{"label": "yes", "confidence": 0.5} for _ in table]


def _exits(*_args: object) -> list[dict[str, JsonValue]]:
    sys.exit(1)


def _reads_label(
    _config: BaseModel,
    _models: Mapping[str, Predictor],
    table: Sequence[Mapping[str, JsonValue]],
) -> list[dict[str, JsonValue]]:
    return [{"label": row["category"], "confidence": 0.5} for row in table]


def _third_differs() -> Block:
    calls = count()

    def apply(
        _config: BaseModel,
        _models: Mapping[str, Predictor],
        table: Sequence[Mapping[str, JsonValue]],
    ) -> list[dict[str, JsonValue]]:
        confidence = 0.5 if next(calls) < 1 else 0.6
        return [{"label": "yes", "confidence": confidence} for _ in table]

    return replace(SOFTEN, apply=apply)


_ROWS_EXAMPLE: Final = _SOFTEN_EXAMPLE
# the reviewer's blocks: what is wrong, the block, the example and the findings
_BAD: Final[dict[str, tuple[Block, Example, list[str]]]] = {
    "links_garbage": (
        _returns({"links": 5, "confidences": "x"}, kind="links@1"),
        _ROWS_EXAMPLE,
        ["output_type"],
    ),
    "links_confidence_7": (
        _returns({"links": [["a", "b"]], "confidences": [7.0]}, kind="links@1"),
        _ROWS_EXAMPLE,
        ["output_type"],
    ),
    "links_lengths": (
        _returns({"links": [["a", "b"]], "confidences": []}, kind="links@1"),
        _ROWS_EXAMPLE,
        ["output_type"],
    ),
    "scores_ids": (
        _returns(
            {"pairs": [{"first": 1, "second": None, "score": 0.5, "held": False}]},
            kind="scores@1",
        ),
        _ROWS_EXAMPLE,
        ["output_type"],
    ),
    "scores_above_1": (
        _returns(
            {"pairs": [{"first": "a", "second": "b", "score": 1.5, "held": False}]},
            kind="scores@1",
        ),
        _ROWS_EXAMPLE,
        ["output_type"],
    ),
    "pairs_features": (
        _returns({"window_days": 5, "pairs": [{**_PAIR, "features": "zz"}]}, kind="pairs@1"),
        _ROWS_EXAMPLE,
        ["output_type"],
    ),
    "not_a_number": (_gives(float("nan")), _ROWS_EXAMPLE, ["output_type"]),
    "label_not_text": (_returns({"label": 1, "confidence": 0.5}), _ROWS_EXAMPLE, ["output_type"]),
    "too_many_rows": (
        _returns(*[{"label": "yes", "confidence": 0.5}] * 3),
        _ROWS_EXAMPLE,
        ["output_type"],
    ),
    "runs_as_job": (_with(runs_as="job"), _ROWS_EXAMPLE, ["descriptor"]),
    "source_phase": (
        _runs(lambda *_: {}, phase="source"),
        _ROWS_EXAMPLE,
        ["descriptor", "not_run"],
    ),
    "writes_the_chain": (
        _runs(lambda *_: {}, phase="freeze", outputs={"chain": "chain@1"}),
        _ROWS_EXAMPLE,
        ["descriptor", "not_run"],
    ),
    "builtin_prefix": (_with(name="apply.mine"), _ROWS_EXAMPLE, ["descriptor"]),
    "fit_block": (TRAIN, _ROWS_EXAMPLE, ["not_run"]),
    "open_config_bad_example": (
        _with(config_model=_Needs),
        _ROWS_EXAMPLE,
        ["config", "example"],
    ),
    "validator_raises": (_with(config_model=_Brittle), _ROWS_EXAMPLE, ["config", "example"]),
    "changes_its_input": (replace(SOFTEN, apply=_mutates), _ROWS_EXAMPLE, ["example"]),
    "exits": (replace(SOFTEN, apply=_exits), _ROWS_EXAMPLE, ["example"]),
    "two_outputs": (
        _with(outputs={"a": PREDICTIONS, "b": PREDICTIONS}),
        _ROWS_EXAMPLE,
        ["descriptor"],
    ),
    "empty_example": (SOFTEN, Example(rows=[]), ["example"]),
    "reads_the_label": (
        replace(SOFTEN, apply=_reads_label),
        _ROWS_EXAMPLE,
        ["example"],
    ),
    "second_differs": (_third_differs(), _ROWS_EXAMPLE, ["deterministic"]),
    "declared_columns": (
        _with(types={"fake.x@1": ["a", "a", ""]}),
        _ROWS_EXAMPLE,
        ["descriptor"],
    ),
    "version_0": (_with(version=0), _ROWS_EXAMPLE, ["descriptor"]),
}


@pytest.mark.parametrize("fault", list(_BAD))
def test_req_015_44_wrong_blocks_give_findings(fault: str) -> None:
    """REQ-015-44: The conformance suite MUST give a finding, and MUST NOT raise, for a block
    with wrong values, a wrong phase or a fault of its own."""
    block, example, findings = _BAD[fault]
    assert check_block(block, example) == findings


def test_req_015_41_the_built_in_prefixes_are_all_known() -> None:
    """REQ-015-41: The suite MUST know each prefix of a built-in block."""
    assert {name.split(".")[0] for name in BUILTIN_BLOCKS} == BUILTIN_PREFIXES
