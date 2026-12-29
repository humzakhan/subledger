"""Discovery, the plan hash and a block that the core does not know. All data is synthetic."""

from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import BaseModel

from subledger.api import pipelines as pipelines_module
from subledger.backends.conformance import WORKER_GROUP
from subledger.core.errors import OpFailure
from subledger.pipelines.checker import check_pipeline, read_document
from subledger.pipelines.registry import BUILTIN_BLOCKS
from subledger.pipelines.types import (
    ROWS,
    Block,
    BlockContext,
    BlockDescriptor,
    NoConfig,
    Port,
    Table,
    expect,
)
from subledger.shapes.enums import Shape
from tests.pipelines.conftest import TASK, LockedProject, document, write_pipeline

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)


def _name_faults(name: str, step: dict[str, Any], shape: Shape) -> list[str]:
    """What the checker says about the name of this step, in a file that holds it alone."""
    content = {"pipeline_version": 1, "name": "example", "task": TASK, "steps": {name: step}}
    document = read_document(yaml.safe_dump(content).encode())
    with pytest.raises(OpFailure) as refused:  # one step is never a whole pipeline
        check_pipeline(document, shape, BUILTIN_BLOCKS)
    return [e.message for e in refused.value.errors if e.message.startswith(f"V1 /steps/{name}:")]


def test_req_015_09_blocks_describe_themselves(locked: Callable[..., LockedProject]) -> None:
    """REQ-015-09: `block.list` and `block.show` MUST return enough to write the file of section
    1.1 without another document, and the example step of every built-in block MUST pass its own
    config check."""
    project = locked()
    listed = project.run("block", "list").envelope["data"]
    assert [line["uses"] for line in listed["blocks"]] == list(BUILTIN_BLOCKS)
    assert set(listed["file"]["example"]) == {"pipeline_version", "name", "task", "seed", "steps"}
    assert "<step>.<output port>" in listed["file"]["steps"]
    assert "chain.freeze" in listed["file"]["result"]
    for uses, block in BUILTIN_BLOCKS.items():
        shown = project.run("block", "show", uses).envelope["data"]
        [(name, step)] = shown["example"].items()
        assert step["uses"] == uses
        assert _name_faults(name, step, block.descriptor.shapes[0]) == [], uses
        assert not [ref for ref in step.get("in", {}).values() if ref.split(".")[0] == name], uses
        assert set(step.get("in", {})) == set(block.descriptor.inputs) == set(shown["inputs"])
        block.descriptor.config_model.model_validate(step.get("config", {}))
        assert shown["config_schema"] == block.descriptor.config_model.model_json_schema()
    # `block list` also gives the name alone, and an agent may ask with it
    by_name = project.run("block", "show", "train.tfidf_logreg").envelope["data"]
    assert by_name == project.run("block", "show", "train.tfidf_logreg@1").envelope["data"]
    only = project.run("block", "list", "--gives", "model@1").envelope["data"]["blocks"]
    assert [line["uses"] for line in only] == [
        "train.pair_logreg@1",
        "train.pair_reranker@1",
        "train.tfidf_logreg@1",
        "train.embedding_head@1",
        "train.lora@1",
        "model.from_task@1",
    ]
    taking = project.run("block", "list", "--accepts", "threshold@1", "--shape", "classify")
    assert [line["uses"] for line in taking.envelope["data"]["blocks"]] == ["chain.freeze@1"]
    unknown = project.run("block", "show", "train.nothing@1")
    assert (unknown.code, unknown.error_code) == (2, "E_BLOCK_UNKNOWN")
    assert "chain.freeze@1" in unknown.envelope["errors"][0]["choices"]


def test_req_015_14_stale_plan_is_refused(locked: Callable[..., LockedProject]) -> None:
    """REQ-015-14: `pipeline.run` MUST return `E_PLAN_STALE` and create no run when the plan hash
    given is not current."""
    project = locked()
    content = document(project.dataset_id)
    path = write_pipeline(project.root, content)

    def check() -> str:
        result = project.run("pipeline", "check", "--file", str(path))
        assert result.code == 0, result.stdout
        return result.envelope["data"]["plan_hash"]

    def run(plan_hash: str) -> tuple[int, str | None]:
        result = project.run("pipeline", "run", "--file", str(path), "--plan-hash", plan_hash)
        return result.code, result.error_code

    def runs() -> int:
        return len(list((project.root / "runs").glob("*/config.json")))

    first = check()
    assert check() == first
    assert runs() == 0
    write_pipeline(project.root, {**content, "seed": 7})
    assert run(first) == (4, "E_PLAN_STALE")
    assert runs() == 0
    write_pipeline(project.root, content)
    assert run(first) == (0, None)
    # The steps of that run are now reused, so the same file has another plan.
    assert run(first) == (4, "E_PLAN_STALE")
    assert runs() == 1
    assert run(check()) == (0, None)
    assert runs() == 2
    assert not list(project.root.glob(".plan-*"))


def _tree(root: Path) -> dict[str, bytes | None]:
    """Every folder and file below `root`, with the content of each file."""
    return {
        path.relative_to(root).as_posix(): path.read_bytes() if path.is_file() else None
        for path in sorted(root.rglob("*"))
    }


def test_req_015_14_check_writes_nothing(
    locked: Callable[..., LockedProject], monkeypatch: pytest.MonkeyPatch
) -> None:
    """SPEC-015 section 1.6 (the plan of REQ-015-14): `pipeline.check` writes no file that holds
    rows. It plans with the rows in memory and checks earlier files where they are."""
    project = locked()
    path = write_pipeline(project.root, document(project.dataset_id))
    assert project.run("pipeline", "run", "--file", str(path)).code == 0
    before = _tree(project.root)

    real = pipelines_module.plan
    during: list[dict[str, bytes | None]] = []

    def watched(*args: Any, **kwargs: Any) -> Any:
        steps = real(*args, **kwargs)
        during.append(_tree(project.root))  # a kill here would leave these files
        return steps

    monkeypatch.setattr(pipelines_module, "plan", watched)
    result = project.run("pipeline", "check", "--file", str(path))
    assert result.code == 0, result.stdout
    planned = result.envelope["data"]["steps"]
    assert [step["step"] for step in planned if step["reused"]] == [
        "baselines",
        "model",
        "output",
        "threshold",
        "chain",
    ]
    assert during == [before]
    assert _tree(project.root) == before


def test_req_015_15_new_block_needs_no_core_change(
    locked: Callable[..., LockedProject], monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-15: A block registered by a test MUST run between two built-in steps with no
    change to the core."""
    got: list[int] = []

    def keep(
        _context: BlockContext, _config: BaseModel, inputs: Mapping[str, object]
    ) -> dict[str, object]:
        table = expect(inputs, "rows", Table)
        got.append(len(table.records))
        return {"rows": table}

    block = Block(
        BlockDescriptor(
            name="test.keep",
            version=1,
            summary="Synthetic: passes its rows on.",
            shapes=[Shape.CLASSIFY],
            inputs={"rows": Port(accepts=[ROWS], use="tune")},
            outputs={"rows": ROWS},
            config_model=NoConfig,
            phase="fit",
            runs_as="inline",
            determinism="exact",
            whole_batch=False,
            source="plugin",
        ),
        run=keep,
    )
    blocks = {**BUILTIN_BLOCKS, "test.keep@1": block}
    monkeypatch.setattr(pipelines_module, "BUILTIN_BLOCKS", blocks)
    project = locked()
    content = document(project.dataset_id)
    steps = content["steps"]
    assert isinstance(steps, dict)
    steps["kept"] = {"uses": "test.keep@1", "in": {"rows": "rows.rows"}}
    steps["threshold"]["in"]["dev"] = "kept.rows"
    path = write_pipeline(project.root, content)
    result = project.run("pipeline", "run", "--file", str(path))
    assert result.code == 0, result.stdout
    assert got == [result.envelope["data"]["n_dev"]]
