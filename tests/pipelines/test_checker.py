"""The whole file is checked before anything trains. All data is synthetic."""

from collections.abc import Callable, Mapping
from typing import Any

import pytest
import yaml

from subledger.core.errors import ErrorCode, OpFailure
from subledger.pipelines.builtin import apply as apply_family
from subledger.pipelines.checker import check_pipeline, read_document
from subledger.pipelines.registry import BUILTIN_BLOCKS
from subledger.pipelines.types import ROWS, Block, BlockDescriptor, NoConfig, Port
from subledger.shapes.enums import Shape
from tests.pipelines.conftest import LockedProject, document, write_pipeline

Edit = Callable[[dict[str, Any]], None]

# A block that keeps only dev rows: no built-in block can put them on a `fit` port.
_DEV_ONLY = Block(
    BlockDescriptor(
        name="test.dev_only",
        version=1,
        summary="Synthetic: passes on the dev rows.",
        shapes=[Shape.CLASSIFY],
        inputs={"rows": Port(accepts=[ROWS], use="tune")},
        outputs={"rows": ROWS},
        config_model=NoConfig,
        phase="apply",
        runs_as="inline",
        determinism="exact",
        whole_batch=False,
        source="builtin",
    ),
    apply=apply_family.BLOCKS[0].apply,
)
_BLOCKS: Mapping[str, Block] = {**BUILTIN_BLOCKS, "test.dev_only@1": _DEV_ONLY}


def _faults(content: dict[str, Any], shape: Shape = Shape.CLASSIFY) -> list[str]:
    with pytest.raises(OpFailure) as refused:
        check_pipeline(read_document(yaml.safe_dump(content).encode()), shape, _BLOCKS)
    assert {item.code for item in refused.value.errors} == {ErrorCode.E_PIPELINE_INVALID}
    return [item.message.partition(": ")[0] for item in refused.value.errors]


def _v1_block(content: dict[str, Any]) -> None:
    content["steps"]["model"]["uses"] = "train.nothing@1"


def _v1_config(content: dict[str, Any]) -> None:
    content["steps"]["model"]["config"] = {"max_iter": "synthetic-secret-value"}


def _v2_type(content: dict[str, Any]) -> None:
    content["steps"]["model"]["in"]["train"] = "baselines.models"


def _v2_empty(content: dict[str, Any]) -> None:
    del content["steps"]["threshold"]["in"]["dev"]


def _v3_unused(content: dict[str, Any]) -> None:
    content["steps"]["spare"] = {
        "uses": "apply.classifier@1",
        "in": {"rows": "rows.rows", "model": "model.model"},
    }


def _v3_cycle(content: dict[str, Any]) -> None:
    content["steps"]["output"]["in"]["rows"] = "output.predictions"


def _v5(content: dict[str, Any]) -> None:
    content["steps"]["kept"] = {"uses": "test.dev_only@1", "in": {"rows": "rows.rows"}}
    content["steps"]["model"]["in"]["train"] = "kept.rows"


def _v8_comparators(content: dict[str, Any]) -> None:
    del content["steps"]["chain"]["in"]["baselines"]
    del content["steps"]["baselines"]


def _v8_no_chain(content: dict[str, Any]) -> None:
    for name in ("chain", "threshold", "output", "model", "baselines"):
        del content["steps"][name]
    content["steps"]["model"] = {
        "uses": "train.classify_baselines@1",
        "in": {"train": "rows.rows", "dev": "rows.rows"},
    }


def _v8_threshold(content: dict[str, Any]) -> None:
    """The threshold is fitted on a second output, and the chain freezes the first."""
    content["steps"]["other"] = {
        "uses": "apply.classifier@1",
        "in": {"rows": "rows.rows", "model": "model.model"},
    }
    content["steps"]["threshold"]["in"]["output"] = "other.predictions"


def _v12(content: dict[str, Any]) -> None:
    content["gate"] = {"coverage": 0.0}


CASES: list[tuple[Edit, str]] = [
    (_v1_block, "V1 /steps/model/uses"),
    (_v1_config, "V1 /steps/model/config/max_iter"),
    (_v2_type, "V2 /steps/model/in/train"),
    (_v2_empty, "V2 /steps/threshold/in/dev"),
    (_v3_unused, "V3 /steps/spare"),
    (_v3_cycle, "V3 /steps"),
    (_v5, "V5 /steps/model/in/train"),
    (_v8_comparators, "V8 /steps/chain/in/baselines"),
    (_v8_threshold, "V8 /steps/chain/in/threshold"),
    (_v12, "V12 /gate"),
]


def test_req_015_03_the_composed_file_passes() -> None:
    checked = check_pipeline(
        read_document(yaml.safe_dump(document()).encode()), Shape.CLASSIFY, BUILTIN_BLOCKS
    )
    assert [step.name for step in checked.steps] == list(document()["steps"])  # pyright: ignore[reportArgumentType]
    assert checked.seed == 1337


@pytest.mark.parametrize(("edit", "fault"), CASES, ids=[edit.__name__[1:] for edit, _ in CASES])
def test_req_015_03_each_rule_refuses(edit: Edit, fault: str) -> None:
    """REQ-015-03: each rule refuses the file, and names itself and a JSON pointer."""
    content: dict[str, Any] = document()
    edit(content)
    faults = _faults(content)
    assert fault in faults, faults


def test_req_015_03_each_rule_refuses_v4_and_a_missing_chain() -> None:
    assert "V4 /steps/model/uses" in _faults(document(), Shape.EXTRACT)
    content: dict[str, Any] = document()
    _v8_no_chain(content)
    assert "V8 /steps" in _faults(content)


def test_req_015_03_no_message_repeats_a_value() -> None:
    content: dict[str, Any] = document()
    _v1_config(content)
    content["steps"]["model"]["in"]["synthetic secret key"] = "synthetic-secret-ref"
    with pytest.raises(OpFailure) as refused:
        check_pipeline(read_document(yaml.safe_dump(content).encode()), Shape.CLASSIFY, _BLOCKS)
    assert not any("secret" in item.message for item in refused.value.errors)


def test_req_015_03_a_repeated_key_or_an_alias_is_refused() -> None:
    repeated = yaml.safe_dump(document()) + "name: again\n"
    with pytest.raises(OpFailure) as refused:
        check_pipeline(read_document(repeated.encode()), Shape.CLASSIFY, BUILTIN_BLOCKS)
    assert refused.value.errors[0].message.startswith("V1 /name")
    with pytest.raises(OpFailure):
        read_document(b"a: &x 1\nb: *x\n")


def test_req_015_03_all_faults_are_returned(locked: Callable[..., LockedProject]) -> None:
    """REQ-015-03: three faults give three errors, before a run is created."""
    project = locked()
    content: dict[str, Any] = document(project.dataset_id)
    content["gate"] = {}
    content["steps"]["threshold"]["in"]["output"] = "model.model"
    content["steps"]["model"]["config"] = {"nothing": 1}
    path = write_pipeline(project.root, content)
    for command in ("check", "run"):
        result = project.run("pipeline", command, "--file", str(path))
        assert result.code == 4, result.stdout
        errors = result.envelope["errors"]
        assert sorted(error["message"].partition(" ")[0] for error in errors) == ["V1", "V12", "V2"]
    assert not list((project.root / "runs").glob("run_*"))
