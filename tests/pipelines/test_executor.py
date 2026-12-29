"""Each port gets the rows of its role. All data is synthetic."""

from collections.abc import Mapping, Sequence
from pathlib import Path

from pydantic import BaseModel

from subledger.backends.base import Predictor
from subledger.core.types import JsonValue
from subledger.pipelines.checker import CheckedStep, Pipeline
from subledger.pipelines.executor import RunSetup, execute
from subledger.pipelines.types import (
    PREDICTIONS,
    ROWS,
    Block,
    BlockContext,
    BlockDescriptor,
    ModelValue,
    NoConfig,
    Port,
    Record,
    Table,
    Use,
    expect,
)
from subledger.shapes.enums import Shape

_ROWS = (
    Record("r1", "train", {"description": "one"}, "alpha"),
    Record("r2", "train", {"description": "two"}, "bravo"),
    Record("r3", "dev", {"description": "three"}, "alpha"),
)


def _block(name: str, ports: dict[str, Use], phase: str, seen: dict[str, object]) -> Block:
    descriptor = BlockDescriptor.model_validate(
        {
            "name": name,
            "version": 1,
            "summary": "Synthetic: records what it gets.",
            "shapes": [Shape.CLASSIFY],
            "inputs": {
                port: Port(accepts=[ROWS, PREDICTIONS], use=use) for port, use in ports.items()
            },
            "outputs": {"out": PREDICTIONS if phase == "apply" else ROWS},
            "config_model": NoConfig,
            "phase": phase,
            "runs_as": "inline",
            "determinism": "exact",
            "whole_batch": False,
            "source": "builtin",
        }
    )

    def run(
        context: BlockContext, _config: BaseModel, inputs: Mapping[str, object]
    ) -> dict[str, object]:
        seen.update({port: expect(inputs, port, Table).records for port in ports})
        seen[f"context of {context.step}"] = context.rows.records
        return {"out": context.rows}

    def apply(
        _config: BaseModel,
        _models: Mapping[str, Predictor],
        table: Sequence[Mapping[str, JsonValue]],
    ) -> list[dict[str, JsonValue]]:
        seen["apply"] = list(table)
        return [{"label": "alpha", "confidence": 1.0} for _ in table]

    return Block(descriptor, apply=apply) if phase == "apply" else Block(descriptor, run=run)


def _no_training(step: str, method: str, params: Mapping[str, int], *, folder: str) -> ModelValue:
    raise AssertionError((step, method, params, folder))


def test_req_015_04_ports_receive_their_role(tmp_path: Path) -> None:
    """REQ-015-04: `fit` gets train rows, `tune` dev rows, and `apply` rows without labels."""
    seen: dict[str, object] = {}
    steps = (
        CheckedStep("source", _block("test.source", {}, "source", seen), NoConfig(), {}),
        CheckedStep(
            "fit",
            _block("test.fit", {"train": "fit", "dev": "tune"}, "fit", seen),
            NoConfig(),
            {"train": ("source", "out"), "dev": ("source", "out")},
        ),
        CheckedStep(
            "apply",
            _block("test.apply", {"rows": "apply"}, "apply", seen),
            NoConfig(),
            {"rows": ("source", "out")},
        ),
        CheckedStep(
            "peek",
            _block("test.peek", {"unlabelled": "apply"}, "fit", seen),
            NoConfig(),
            {"unlabelled": ("source", "out")},
        ),
        CheckedStep(
            "after",
            _block("test.after", {"output": "apply"}, "freeze", seen),
            NoConfig(),
            {"output": ("apply", "out")},
        ),
    )
    execute(
        Pipeline("test", "tag-memo", 1, steps, "pl_synthetic", {}),
        RunSetup(tmp_path, _ROWS, "category", ("alpha", "bravo"), "0.1", "dh_x", _no_training),
        input_hashes={},
        jobs={},
    )
    assert seen["train"] == _ROWS[:2]
    assert seen["dev"] == _ROWS[2:]
    assert seen["apply"] == [row.values for row in _ROWS]
    unlabelled = seen["unlabelled"]  # an `apply` port straight on the labelled source rows
    assert isinstance(unlabelled, tuple)
    assert [(r.row_id, r.label) for r in unlabelled] == [("r1", None), ("r2", None), ("r3", None)]
    assert seen["context of source"] == _ROWS  # no other block is handed the rows
    assert [seen[f"context of {step}"] for step in ("fit", "peek", "after")] == [(), (), ()]
    output = seen["output"]
    assert isinstance(output, tuple)
    assert [(r.row_id, r.label) for r in output] == [("r1", None), ("r2", None), ("r3", None)]
