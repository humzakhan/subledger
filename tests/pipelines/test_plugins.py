"""Blocks from installed packages (SPEC-015 section 1.9). All packages and data are synthetic."""

import importlib
import json
import sys
from collections.abc import Callable, Iterator
from importlib.metadata import distribution
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Final, cast

import pytest

from subledger.backends.base import verify_manifest
from subledger.backends.registry import load_predictor
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.privacy import PrivacyPolicy
from subledger.core.types import JsonValue
from subledger.pipelines import plugins
from subledger.pipelines.chain import ChainPredictor
from subledger.pipelines.registry import BUILTIN_BLOCKS, load_blocks
from subledger.pipelines.types import BlockContext, NoConfig, Record, Table
from subledger.surfaces.mcp_calls import call_tool
from subledger.surfaces.mcp_manifest import TOOLS
from subledger.testing.fake_block import SoftenConfig, install_fake, write_package
from tests.pipelines.conftest import TASK, LockedProject, document, write_pipeline

_PACKAGES: Final = ("fake_plugin", "bad_plugin", "bad_same", "bad_two")
_ROW_TEXT: Final = (" memo", "birch", "cedar")  # text of the synthetic rows


def _forget() -> None:
    for name in [name for name in sys.modules if name.split(".")[0] in _PACKAGES]:
        del sys.modules[name]
    importlib.invalidate_caches()


@pytest.fixture
def site(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Path]:
    """An empty folder on `sys.path` for packages that a test installs."""
    root = tmp_path_factory.mktemp("site")
    _forget()
    monkeypatch.syspath_prepend(str(root))
    yield root
    _forget()


def softened(dataset_id: str) -> dict[str, object]:
    """The composed pipeline with the plugin step between the labels and the threshold."""
    content = document(dataset_id)
    steps = content["steps"]
    assert isinstance(steps, dict)
    steps["soft"] = {"uses": "fake.soften@1", "in": {"predictions": "output.predictions"}}
    steps["threshold"]["in"]["output"] = "soft.predictions"
    steps["chain"]["in"]["output"] = "soft.predictions"
    return content


def _call(name: str, arguments: dict[str, object]) -> tuple[dict[str, Any], str]:
    def unexpected(err: Exception) -> None:
        raise err

    tool = next(tool for tool in TOOLS if tool.name == name)
    line, _ = call_tool(tool, arguments, on_unexpected=unexpected)
    return json.loads(line), line


def _steps(project: LockedProject, run_id: str) -> dict[str, dict[str, Any]]:
    folder = project.root / "runs" / run_id / "steps"
    return {path.parent.name: json.loads(path.read_bytes()) for path in folder.glob("*/step.json")}


def _run(project: LockedProject, path: Path) -> dict[str, Any]:
    result = project.run("pipeline", "run", "--file", str(path))
    assert result.code == 0, result.stdout
    return result.envelope


_LEAVES: Final = """
from dataclasses import replace

from subledger.testing.fake_block import SOFTEN

_UPDATE = {"name": "bad.cloud", "data_leaves_machine": True}
BLOCK = replace(SOFTEN, descriptor=SOFTEN.descriptor.model_copy(update=_UPDATE))
"""


def test_req_015_40_installed_package_adds_a_block(
    locked: Callable[..., LockedProject], site: Path
) -> None:
    """REQ-015-40: An installed package MUST add a block that `block.list` shows and
    `pipeline.run` runs, with no change to the core."""
    project = locked(privacy_class="local_only")
    install_fake(site)
    write_package(
        site,
        "bad_plugin",
        entries={"subledger.blocks": {"bad.cloud@1": "bad_plugin:BLOCK"}},
        modules={"bad_plugin/__init__.py": _LEAVES},
    )

    listed = project.run("block", "list")
    assert listed.code == 0, listed.stdout
    uses = [line["uses"] for line in listed.envelope["data"]["blocks"]]
    assert uses == [*BUILTIN_BLOCKS, "bad.cloud@1", "fake.constant@1", "fake.soften@1"]
    assert listed.envelope["warnings"] == []
    agent, _ = _call("block_list", {"project": str(project.root)})
    assert agent["data"] == listed.envelope["data"]
    shown, _ = _call("block_show", {"name": "fake.soften@1", "project": str(project.root)})
    # the block claims `builtin`: the core says where it was found
    assert shown["data"]["source"] == "plugin"
    assert shown["data"]["data_leaves_machine"] is False
    leaves, _ = _call("block_show", {"name": "bad.cloud@1", "project": str(project.root)})
    assert leaves["data"]["data_leaves_machine"] is True

    path = write_pipeline(project.root, softened(project.dataset_id))
    envelope = _run(project, path)
    assert [item["code"] for item in envelope["warnings"]] == ["plugin_blocks"]
    run_id = envelope["data"]["run_id"]
    run_dir = project.root / "runs" / run_id
    lock = json.loads((run_dir / "pipeline.lock.json").read_bytes())
    found = {name: step["plugin"] for name, step in lock["steps"].items() if "plugin" in step}
    assert list(found) == ["soft"]
    assert (found["soft"]["package"], found["soft"]["version"]) == ("fake_plugin", "1.0")
    assert found["soft"]["code_hash"] == load_blocks().blocks["fake.soften@1"].code != ""

    chain = run_dir / "artifacts" / "chain"
    assert verify_manifest(chain).predictor == "chain-unvetted"
    row = {"date": "2025-01-01", "description": "ash memo"}
    [served] = load_predictor(chain).predict([row])
    assert 0 < float(str(served["confidence"])) <= 0.9

    again = _run(project, path)["data"]["run_id"]
    assert _steps(project, again)["soft"]["reused"] is True

    # V9: a block that says data leaves the machine gets no `local_only` rows
    content = softened(project.dataset_id)
    steps = content["steps"]
    assert isinstance(steps, dict)
    steps["soft"]["uses"] = "bad.cloud@1"
    refused = project.run("pipeline", "run", "--file", str(write_pipeline(project.root, content)))
    assert (refused.code, refused.error_code) == (8, "E_PRIVACY_REFUSED"), refused.stdout


_DERIVED: Final = """
from dataclasses import replace

from pydantic import BaseModel

from subledger.pipelines.types import Port
from subledger.testing.fake_block import SOFTEN


class Open(BaseModel):
    percent: int = 90


def derive(**update):
    return replace(SOFTEN, descriptor=SOFTEN.descriptor.model_copy(update=update))
"""

_RAISES: Final = """
from dataclasses import replace

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.testing.fake_block import SOFTEN


def apply(config, models, table):
    text = "row text: " + str([dict(row) for row in table])
    raise {kind}


BLOCK = replace(
    SOFTEN, descriptor=SOFTEN.descriptor.model_copy(update={{"name": "bad.block"}}), apply=apply
)
"""

# fault: (entry name, module text)
_FAULTS: Final = {
    "import_raises": ("bad.block@1", "raise RuntimeError('synthetic fault')"),
    "import_exits": ("bad.block@1", "raise SystemExit(3)"),
    "attribute_raises": (
        "bad.block@1",
        "def __getattr__(name):\n    raise RuntimeError('synthetic fault')",
    ),
    "wrong_type": ("bad.block@1", "BLOCK = {'name': 'bad.block'}"),
    "name_differs": ("bad.block@1", _DERIVED + "BLOCK = derive(name='bad.other')"),
    "builtin_name": ("apply.classifier@1", _DERIVED + "BLOCK = derive(name='apply.classifier')"),
    "builtin_prefix": ("apply.block@1", _DERIVED + "BLOCK = derive(name='apply.block')"),
    "duplicate": ("fake.soften@1", "from subledger.testing.fake_block import SOFTEN as BLOCK"),
    "label_port": (
        "bad.block@1",
        _DERIVED
        + "BLOCK = derive(name='bad.block', "
        + "inputs={'predictions': Port(accepts=['predictions@1'], use='fit')})",
    ),
    "freeze_phase": ("bad.block@1", _DERIVED + "BLOCK = derive(name='bad.block', phase='freeze')"),
    "job": ("bad.block@1", _DERIVED + "BLOCK = derive(name='bad.block', runs_as='job')"),
    "open_config": (
        "bad.block@1",
        _DERIVED + "BLOCK = derive(name='bad.block', config_model=Open)",
    ),
    "foreign_type": (
        "bad.block@1",
        _DERIVED + "BLOCK = derive(name='bad.block', outputs={'predictions': 'other.notes@1'})",
    ),
    "apply_raises": ("bad.block@1", _RAISES.format(kind="ValueError(text)")),
    "apply_raises_known": (
        "bad.block@1",
        _RAISES.format(kind="SubledgerError(ErrorCode.E_VALIDATION, text, text)"),
    ),
}


@pytest.mark.parametrize("fault", list(_FAULTS))
def test_req_015_41_plugin_cannot_replace_or_break(
    fault: str, locked: Callable[..., LockedProject], site: Path
) -> None:
    """REQ-015-41: A plugin MUST NOT replace a built-in block, use a built-in prefix or set its
    own source, and a faulty plugin MUST NOT stop any other block."""
    project = locked(privacy_class="local_only")
    entry, module = _FAULTS[fault]
    install_fake(site)
    write_package(
        site,
        "bad_plugin",
        entries={"subledger.blocks": {entry: "bad_plugin:BLOCK"}},
        modules={"bad_plugin/__init__.py": module},
    )

    listed = project.run("block", "list")
    assert listed.code == 0, listed.stdout
    uses = [line["uses"] for line in listed.envelope["data"]["blocks"]]
    registry = load_blocks()
    for name, block in BUILTIN_BLOCKS.items():
        assert registry.blocks[name] is block
    assert "fake.constant@1" in uses
    warned = " ".join(item["message"] for item in listed.envelope["warnings"])

    if fault.startswith("apply_raises"):  # it loads, and fails only when it runs
        content = softened(project.dataset_id)
        steps = content["steps"]
        assert isinstance(steps, dict)
        steps["soft"]["uses"] = "bad.block@1"
        path = write_pipeline(project.root, content)
        result = project.run("pipeline", "run", "--file", str(path))
        assert (result.code != 0, result.error_code) == (True, "E_VALIDATION"), result.stdout
        assert result.envelope["errors"][0]["message"] == "The plugin block bad.block@1 failed."
        output = result.stdout + result.stderr
        assert not [word for word in _ROW_TEXT if word in output]
        return

    assert entry in warned
    assert [item["code"] for item in listed.envelope["warnings"]] == ["plugin_skipped"]
    if fault == "duplicate":  # neither of the two is registered
        assert "fake.soften@1" not in uses
    else:
        assert "fake.soften@1" in uses
        assert entry not in registry.blocks or registry.blocks[entry] is BUILTIN_BLOCKS[entry]
    assert len(uses) == len(set(uses))
    if entry not in registry.blocks:  # `block show` says why it is not there
        shown, _ = _call("block_show", {"name": entry, "project": str(project.root)})
        [error] = shown["errors"]
        assert error["code"] == "E_BLOCK_UNKNOWN"
        assert error["message"].startswith("This plugin block is not registered: ")
        assert error["message"].removesuffix(".").split(": ")[1] in warned


def test_req_015_43_any_package_file_changes_the_key(
    locked: Callable[..., LockedProject], site: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-43: A change to any file of a plugin package MUST change the key of its steps."""
    project = locked()
    install_fake(site)
    path = write_pipeline(project.root, softened(project.dataset_id))

    def keys() -> dict[str, Any]:
        steps = _steps(project, _run(project, path)["data"]["run_id"])
        return {name: (step["key"], step["reused"]) for name, step in steps.items()}

    first = keys()
    assert first["soft"][0] is not None
    assert keys()["soft"] == (first["soft"][0], True)

    for changed in ("data.txt", "added.py"):  # neither is the module of the block
        (site / "fake_plugin" / changed).write_text(f"{changed} = 1\n", "utf-8")
        # edited after this process loaded it: what runs may not be what is on disk
        stale = keys()
        assert stale["soft"] == (None, False)
        assert not any(reused for _, reused in stale.values())
        monkeypatch.setattr(plugins, "_LOADED", {})  # as a new process
        fresh = keys()
        assert fresh["soft"][0] not in (None, first["soft"][0])
        assert fresh["soft"][1] is False
        assert fresh["output"][1] is True  # a built-in step before it is still reused

    # a package whose files cannot be listed has no key and is never reused
    info = site / "fake_plugin-1.0.dist-info" / "RECORD"
    info.write_text(
        "".join(line for line in info.read_text("utf-8").splitlines(True) if ".dist-info" in line),
        "utf-8",
    )
    monkeypatch.setattr(plugins, "_LOADED", {})
    keys()
    assert keys()["soft"] == (None, False)


_TYPED: Final = """
from dataclasses import replace

from subledger.testing.fake_block import SOFTEN

_UPDATE = {{
    "name": "bad.{name}",
    "outputs": {{"predictions": "bad.notes@1"}},
    "types": {{"bad.notes@1": {columns}}},
}}
BLOCK = replace(SOFTEN, descriptor=SOFTEN.descriptor.model_copy(update=_UPDATE))
"""


def test_req_015_41_a_second_declaration_of_a_type_is_skipped(
    locked: Callable[..., LockedProject], site: Path
) -> None:
    """REQ-015-41: A plugin that declares a type with other columns than a plugin before it MUST
    NOT be registered, and MUST NOT stop any other block."""
    project = locked()
    for package, name, columns in (
        ("bad_plugin", "one", ["kind", "text"]),
        ("bad_same", "same", ["text", "kind"]),  # the same columns: no conflict
        ("bad_two", "two", ["kind", "other"]),
    ):
        write_package(
            site,
            package,
            entries={"subledger.blocks": {f"bad.{name}@1": f"{package}:BLOCK"}},
            modules={f"{package}/__init__.py": _TYPED.format(name=name, columns=columns)},
        )

    listed = project.run("block", "list")
    assert listed.code == 0, listed.stdout
    uses = [line["uses"] for line in listed.envelope["data"]["blocks"]]
    assert uses == [*BUILTIN_BLOCKS, "bad.one@1", "bad.same@1"]
    [warning] = listed.envelope["warnings"]
    assert warning["code"] == "plugin_skipped"
    assert "bad.two@1" in warning["message"]
    assert "declares a type differently" in warning["message"]


def test_req_015_43_the_chain_refuses_a_changed_package(
    locked: Callable[..., LockedProject], site: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-43: A chain MUST NOT load with a plugin package other than the one it was made
    with."""
    project = locked()
    install_fake(site)
    path = write_pipeline(project.root, softened(project.dataset_id))
    chain = project.root / "runs" / _run(project, path)["data"]["run_id"] / "artifacts" / "chain"
    load_predictor(chain)

    (site / "fake_plugin" / "data.txt").write_text("changed", "utf-8")
    for new_process in (False, True):
        if new_process:
            monkeypatch.setattr(plugins, "_LOADED", {})
        with pytest.raises(SubledgerError) as refused:
            load_predictor(chain)
        assert refused.value.code is ErrorCode.E_VALIDATION


def test_req_015_11_a_served_step_is_held_to_the_policy_the_task_has_now(
    locked: Callable[..., LockedProject], site: Path
) -> None:
    """REQ-015-11: V9 MUST apply to a served plugin step when the task allows less than when
    the chain was made. The carve freezes the class, but not the list of allowed destinations."""
    project = locked(privacy_class="cloud_allowed, allow: [bad.cloud]")
    write_package(
        site,
        "bad_plugin",
        entries={"subledger.blocks": {"bad.cloud@1": "bad_plugin:BLOCK"}},
        modules={"bad_plugin/__init__.py": _LEAVES},
    )
    content = softened(project.dataset_id)
    steps = content["steps"]
    assert isinstance(steps, dict)
    steps["soft"]["uses"] = "bad.cloud@1"
    path = write_pipeline(project.root, content)
    run_id = _run(project, path)["data"]["run_id"]
    predictor = load_predictor(project.root / "runs" / run_id / "artifacts" / "chain")
    assert isinstance(predictor, ChainPredictor)

    predictor.check_privacy(PrivacyPolicy.model_validate({"class": "public"}))
    with pytest.raises(SubledgerError) as refused:
        predictor.check_privacy(PrivacyPolicy())  # local_only
    assert refused.value.code is ErrorCode.E_PRIVACY_REFUSED

    row = '{"date":"2024-01-01","description":"alpha memo"}'
    ask = ("predict", "run", "--task", TASK, "--run", run_id, "--input", row)
    served = project.run(*ask)
    assert served.envelope["data"]["run_id"] == run_id, served.stdout
    task_file = project.root / "tasks" / TASK / "task.yaml"
    text = task_file.read_text("utf-8")
    assert "allow: [bad.cloud]" in text
    task_file.write_text(text.replace("allow: [bad.cloud]", "allow: [elsewhere]"), "utf-8")
    stopped = project.run(*ask)
    assert [item["code"] for item in stopped.envelope["errors"]] == ["E_PRIVACY_REFUSED"]


def trained_by_plugin(dataset_id: str) -> dict[str, object]:
    """Built-in served steps only; the model they use has the plugin's own predictor."""
    content = document(dataset_id)
    steps = content["steps"]
    assert isinstance(steps, dict)
    steps["model"] = {"uses": "fake.constant@1", "in": {"train": "rows.rows"}}
    return content


_BAD_PREDICTOR: Final = """

from subledger.core.errors import ErrorCode, SubledgerError

_built = load_constant


def load_constant(artifact_dir, manifest):
    flag = Path(__file__).parents[1] / "fault.txt"
    fault = flag.read_text("utf-8") if flag.exists() else ""
    secret = "row text: ash memo birch cedar"
    if fault == "load_known":
        raise SubledgerError(ErrorCode.E_VALIDATION, secret, secret)
    if fault == "load_other":
        raise ValueError(secret)
    if fault == "load_exits":
        raise SystemExit(secret)
    model = _built(artifact_dir, manifest)
    answer = model.predict

    def predict(inputs):
        seen = "row text: " + str([dict(row) for row in inputs])
        if fault == "predict_known":
            raise SubledgerError(ErrorCode.E_VALIDATION, seen, seen)
        if fault == "predict_other":
            raise ValueError(seen)
        if fault == "predict_bad":
            return [{"label": seen, "confidence": 7.0} for _ in inputs]
        return answer(inputs)

    model.predict = predict
    return model
"""
PREDICTOR_FAILED: Final = "A predictor of an installed package failed."


def install_faulty_predictor(site: Path) -> None:
    """The fake plugin, whose predictor does what the file `fault.txt` in `site` says."""
    install_fake(site)
    module = site / "fake_plugin" / "blocks.py"
    module.write_text(module.read_text("utf-8") + _BAD_PREDICTOR, "utf-8")


def test_req_015_41_a_faulty_predictor_says_nothing_of_the_rows(
    locked: Callable[..., LockedProject], site: Path
) -> None:
    """REQ-015-08: No error of a predictor that a plugin supplies may reach a caller, when it
    loads or when it predicts, over the CLI or MCP."""
    project = locked(privacy_class="local_only")
    install_faulty_predictor(site)
    path = write_pipeline(project.root, trained_by_plugin(project.dataset_id))
    flag = site / "fault.txt"
    row: dict[str, JsonValue] = {"date": "2025-01-01", "description": "ash memo"}

    def silent(text: str) -> None:
        assert not [word for word in _ROW_TEXT if word in text], text

    flag.write_text("predict_known", "utf-8")
    result = project.run("pipeline", "run", "--file", str(path))
    assert (result.error_code, result.envelope["errors"][0]["message"]) == (
        "E_VALIDATION",
        PREDICTOR_FAILED,
    ), result.stdout
    silent(result.stdout + result.stderr)
    agent, line = _call("pipeline_run", {"file": str(path), "project": str(project.root)})
    assert agent["errors"][0]["message"] == PREDICTOR_FAILED, line
    silent(line)

    flag.unlink()  # a chain made with a sound predictor, which fails later
    run_id = _run(project, path)["data"]["run_id"]
    chain = project.root / "runs" / run_id / "artifacts" / "chain"
    flag.write_text("predict_other", "utf-8")
    at = ("--run", run_id, "--input", json.dumps(row))
    served = project.run("predict", "run", "--task", TASK, *at)
    assert served.envelope["errors"][0]["message"] == PREDICTOR_FAILED, served.stdout
    silent(served.stdout + served.stderr)

    for fault in ("load_known", "load_other", "load_exits", "predict_bad"):
        flag.write_text(fault, "utf-8")
        with pytest.raises(SubledgerError) as refused:
            load_predictor(chain).predict([row])
        assert refused.value.message == PREDICTOR_FAILED, fault
        silent(f"{refused.value.message} {refused.value.hint}")
        assert refused.value.__cause__ is None


_WIRED: Final = """
from dataclasses import replace

from subledger.pipelines.types import Port
from subledger.testing.fake_block import SOFTEN, TRAIN


def block(name, inputs, output, kind):
    def run(context, config, values):
        [port] = [port for port in values if port != "output"]
        return {output: values[port]}

    update = {"name": name, "inputs": inputs, "outputs": {output: kind}}
    return replace(TRAIN, descriptor=TRAIN.descriptor.model_copy(update=update), run=run)


THRESHOLD = block(
    "bad.threshold",
    {
        "threshold": Port(accepts=["threshold@1"], use="apply"),
        "output": Port(accepts=["predictions@1"], use="tune"),
    },
    "threshold",
    "threshold@1",
)
COMPARATORS = block(
    "bad.comparators",
    {"models": Port(accepts=["models@1"], use="apply")},
    "models",
    "models@1",
)
# an apply step: the core puts the labels back on its rows for the port that reads them
update = {
    "name": "bad.rows",
    "inputs": {"rows": Port(accepts=["rows@1"], use="apply")},
    "outputs": {"rows": "rows@1"},
}
ROWS = replace(
    SOFTEN,
    descriptor=SOFTEN.descriptor.model_copy(update=update),
    apply=lambda config, models, table: [dict(row) for row in table],
)
"""

# case: (the plugin step, its inputs, the step and port that read it, the chain's predictor)
_PATHS: Final = {
    "threshold": (
        "bad.threshold@1",
        {"threshold": "threshold.threshold", "output": "output.predictions"},
        ("chain", "threshold", "x.threshold"),
        "chain-unvetted",
    ),
    "comparators": (
        "bad.comparators@1",
        {"models": "baselines.models"},
        ("chain", "baselines", "x.models"),
        "chain-unvetted",
    ),
    # two steps above the chain: the rows the comparators are fitted on
    "baseline_rows": (
        "bad.rows@1",
        {"rows": "rows.rows"},
        ("baselines", "train", "x.rows"),
        "chain-unvetted",
    ),
    "threshold_rows": (
        "bad.rows@1",
        {"rows": "rows.rows"},
        ("threshold", "dev", "x.rows"),
        "chain-unvetted",
    ),
    # on the path of the candidate model only: the scorer measures what it does
    "model_rows": ("bad.rows@1", {"rows": "rows.rows"}, ("model", "train", "x.rows"), "chain"),
}


@pytest.mark.parametrize("case", list(_PATHS))
def test_req_015_42_a_plugin_that_judges_the_chain_makes_it_unvetted(
    case: str, locked: Callable[..., LockedProject], site: Path
) -> None:
    """REQ-015-42: A plugin step anywhere upstream of the threshold or the comparators MUST make
    the chain `chain-unvetted`; one on the path of the candidate model only MUST NOT."""
    project = locked()
    write_package(
        site,
        "bad_plugin",
        entries={
            "subledger.blocks": {
                "bad.threshold@1": "bad_plugin:THRESHOLD",
                "bad.comparators@1": "bad_plugin:COMPARATORS",
                "bad.rows@1": "bad_plugin:ROWS",
            }
        },
        modules={"bad_plugin/__init__.py": _WIRED},
    )
    uses, inputs, (reader, port, ref), predictor = _PATHS[case]
    content = document(project.dataset_id)
    steps = content["steps"]
    assert isinstance(steps, dict)
    steps["x"] = {"uses": uses, "in": inputs}
    steps[reader]["in"][port] = ref

    run_id = _run(project, write_pipeline(project.root, content))["data"]["run_id"]

    chain = project.root / "runs" / run_id / "artifacts" / "chain"
    assert verify_manifest(chain).predictor == predictor


_RUNS: Final = """
from dataclasses import replace

from subledger.pipelines.types import ROWS, ModelValue
from subledger.testing.fake_block import TRAIN


def run(context, config, inputs):
    made = TRAIN.run(context, config, inputs)
    text = str([dict(record.values) for record in inputs["train"].records])
    {body}


update = {{"name": "bad.block", "types": {{"bad.frame@1": ["other"]}}}}
update["outputs"] = {{"model": {kind!r}}}
BLOCK = replace(TRAIN, descriptor=TRAIN.descriptor.model_copy(update=update), run=run)
"""

# fault: (what `run` does, the type of its output)
_OUTPUTS: Final = {
    "missing": ("return {}", "model@1"),
    "extra": ("return {**made, 'more': 1}", "model@1"),
    "nothing": ("return None", "model@1"),
    "wrong_type": ("return {'model': text}", "model@1"),
    "key_is_row_text": ("return {text: made['model']}", "model@1"),
    "outside_the_run": (
        "return {'model': ModelValue('model', context.out_dir.parents[3])}",
        "model@1",
    ),
    "name_is_a_path": (
        "return {'model': ModelValue('../../x', made['model'].directory)}",
        "model@1",
    ),
    "columns": ("return {'model': inputs['train']}", "bad.frame@1"),
}


def _bad_run(site: Path, body: str, kind: str) -> None:
    write_package(
        site,
        "bad_plugin",
        entries={"subledger.blocks": {"bad.block@1": "bad_plugin:BLOCK"}},
        modules={"bad_plugin/__init__.py": _RUNS.format(body=body, kind=kind)},
    )


@pytest.mark.parametrize("fault", list(_OUTPUTS))
def test_req_015_41_wrong_outputs_of_a_run_step_name_the_block(fault: str, site: Path) -> None:
    """REQ-015-41: What a plugin's `run` gives MUST fit its ports, and a fault of the plugin MUST
    name the block."""
    _bad_run(site, *_OUTPUTS[fault])
    block = load_blocks().blocks["bad.block@1"]
    assert block.run is not None
    run_dir = site / "run"
    context = SimpleNamespace(
        out_dir=run_dir / "artifacts" / "x",
        step="model",
        labels=["yes", "no"],
        label_field="category",
        max_accepted_error=0.1,
        dataset_hash="0" * 64,
    )
    train = Table((Record("r1", "train", {"description": "birch memo"}, "yes"),))

    with pytest.raises(SubledgerError) as refused:
        block.run(cast("BlockContext", context), NoConfig(), {"train": train})

    assert refused.value.message == "The plugin block bad.block@1 failed."
    assert refused.value.code is ErrorCode.E_VALIDATION


def test_req_015_41_a_fault_of_a_run_step_is_not_a_fault_of_subledger(
    locked: Callable[..., LockedProject], site: Path
) -> None:
    """REQ-015-41: A wrong output of a plugin MUST be reported as the plugin's fault."""
    project = locked(privacy_class="local_only")
    _bad_run(site, *_OUTPUTS["key_is_row_text"])
    content = document(project.dataset_id)
    steps = content["steps"]
    assert isinstance(steps, dict)
    steps["model"] = {"uses": "bad.block@1", "in": {"train": "rows.rows"}}

    result = project.run("pipeline", "run", "--file", str(write_pipeline(project.root, content)))

    assert (result.error_code, result.envelope["errors"][0]["message"]) == (
        "E_VALIDATION",
        "The plugin block bad.block@1 failed.",
    ), result.stdout
    assert not [word for word in _ROW_TEXT if word in result.stdout + result.stderr]


_APPLIES: Final = """
from dataclasses import replace

from subledger.testing.fake_block import SOFTEN


def apply(config, models, table):
    for row in table:
        row["label"] = "changed"
    {body}


update = {{"name": "bad.block", "types": {{"bad.notes@1": ["label", "confidence"]}}}}
update["outputs"] = {{"predictions": {kind!r}}}
BLOCK = replace(SOFTEN, descriptor=SOFTEN.descriptor.model_copy(update=update), apply=apply)
"""

_ANSWERS: Final = {
    "confidence_7": ("return [{'label': 'a', 'confidence': 7.0} for _ in table]", "predictions@1"),
    "one_row_more": (
        "return [{'label': 'a', 'confidence': 0.5} for _ in [*table, 1]]",
        "predictions@1",
    ),
    "other_columns": ("return [{'label': 'a'} for _ in table]", "bad.notes@1"),
}


def _bad_apply(site: Path, body: str, kind: str) -> None:
    write_package(
        site,
        "bad_plugin",
        entries={"subledger.blocks": {"bad.block@1": "bad_plugin:BLOCK"}},
        modules={"bad_plugin/__init__.py": _APPLIES.format(body=body, kind=kind)},
    )


@pytest.mark.parametrize("fault", list(_ANSWERS))
def test_req_015_44_an_installed_block_is_checked_when_it_runs(fault: str, site: Path) -> None:
    """REQ-015-44: An output that does not fit its type MUST be refused when the block runs."""
    _bad_apply(site, *_ANSWERS[fault])
    block = load_blocks().blocks["bad.block@1"]
    assert block.apply is not None

    with pytest.raises(SubledgerError) as refused:
        block.apply(SoftenConfig(), {}, [{"label": "yes", "confidence": 0.8}])

    assert refused.value.message == "The plugin block bad.block@1 failed."


def test_req_015_41_a_plugin_gets_a_copy_of_its_input(site: Path) -> None:
    """REQ-015-41: A plugin MUST NOT change a table that another step reads."""
    _bad_apply(site, "return [{'label': 'a', 'confidence': 0.5} for _ in table]", "predictions@1")
    write_package(
        site,
        "bad_two",
        entries={"subledger.blocks": {"bad.writes@1": "bad_two:BLOCK"}},
        modules={"bad_two/__init__.py": _WRITES},
    )
    blocks = load_blocks().blocks
    applies, runs = blocks["bad.block@1"], blocks["bad.writes@1"]
    assert applies.apply is not None
    assert runs.run is not None
    table = [{"label": "yes", "confidence": 0.8}]
    applies.apply(SoftenConfig(), {}, table)
    assert table == [{"label": "yes", "confidence": 0.8}]

    record = Record("r1", "train", {"description": "ash"}, "yes")
    context = cast("BlockContext", SimpleNamespace(out_dir=site / "run" / "steps" / "x"))
    runs.run(context, NoConfig(), {"train": Table((record,))})
    assert record.values == {"description": "ash"}


_WRITES: Final = """
from dataclasses import replace

from subledger.pipelines.types import ROWS
from subledger.testing.fake_block import TRAIN


def run(context, config, inputs):
    for record in inputs["train"].records:
        record.values["description"] = "changed"
    return {"rows": inputs["train"]}


update = {"name": "bad.writes", "outputs": {"rows": ROWS}}
BLOCK = replace(TRAIN, descriptor=TRAIN.descriptor.model_copy(update=update), run=run)
"""

_NOTED: Final = """
from dataclasses import replace

from subledger.pipelines.types import Port
from subledger.testing.fake_block import SOFTEN, TRAIN

TYPES = {"bad.notes@1": ["label", "confidence"]}


def run(context, config, inputs):
    return {"notes": inputs["predictions"]}


update = {
    "name": "bad.note",
    "types": TYPES,
    "inputs": {"predictions": Port(accepts=["predictions@1"], use="apply")},
    "outputs": {"notes": "bad.notes@1"},
}
NOTE = replace(TRAIN, descriptor=TRAIN.descriptor.model_copy(update=update), run=run)
update = {
    "name": "bad.back",
    "types": TYPES,
    "inputs": {"notes": Port(accepts=["bad.notes@1"], use="apply")},
}
BACK = replace(SOFTEN, descriptor=SOFTEN.descriptor.model_copy(update=update))
"""


def test_req_015_07_a_served_path_is_followed_through_a_declared_type(
    locked: Callable[..., LockedProject], site: Path
) -> None:
    """REQ-015-07: V7 MUST follow the served path through a type that a plugin declares."""
    project = locked()
    write_package(
        site,
        "bad_plugin",
        entries={
            "subledger.blocks": {"bad.note@1": "bad_plugin:NOTE", "bad.back@1": "bad_plugin:BACK"}
        },
        modules={"bad_plugin/__init__.py": _NOTED},
    )
    content = document(project.dataset_id)
    steps = content["steps"]
    assert isinstance(steps, dict)
    steps["note"] = {"uses": "bad.note@1", "in": {"predictions": "output.predictions"}}
    steps["back"] = {"uses": "bad.back@1", "in": {"notes": "note.notes"}}
    steps["threshold"]["in"]["output"] = "back.predictions"
    steps["chain"]["in"]["output"] = "back.predictions"

    result = project.run("pipeline", "check", "--file", str(write_pipeline(project.root, content)))

    assert result.code != 0, result.stdout
    assert "a served step cannot be a step that is fitted" in result.stdout


def test_req_015_43_a_failed_import_leaves_no_hash(
    site: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-015-43: After a failed import, the package MUST have no hash in this process."""
    install_fake(site)
    module = site / "fake_plugin" / "blocks.py"
    sound = module.read_text("utf-8")
    module.write_text("raise RuntimeError('synthetic fault')\n", "utf-8")
    assert "fake.soften@1" not in load_blocks().blocks
    module.write_text(sound, "utf-8")
    importlib.invalidate_caches()
    assert load_blocks().blocks["fake.soften@1"].code == ""
    monkeypatch.setattr(plugins, "_LOADED", {})  # as a new process
    assert load_blocks().blocks["fake.soften@1"].code != ""


def test_req_015_41_a_damaged_list_of_files_stops_no_other_block(site: Path) -> None:
    """REQ-015-41: A package whose list of files cannot be read MUST NOT stop any other block,
    and its own block has no hash."""
    install_fake(site)
    record = site / "fake_plugin-1.0.dist-info" / "RECORD"
    record.write_text("\n" + record.read_text("utf-8"), "utf-8")
    with pytest.raises(TypeError):
        _ = distribution("fake_plugin").files  # the fault that this test needs

    blocks = load_blocks().blocks

    assert set(BUILTIN_BLOCKS) <= set(blocks)
    assert blocks["fake.soften@1"].code == ""


def test_req_015_43_a_function_outside_the_package_leaves_no_hash(site: Path) -> None:
    """REQ-015-43: A block whose function is not in its package MUST NOT get a hash from it."""
    write_package(
        site,
        "bad_plugin",
        entries={"subledger.blocks": {"bad.cloud@1": "bad_plugin:BLOCK"}},
        modules={"bad_plugin/__init__.py": _LEAVES},  # the function is Subledger's test block
    )
    block = load_blocks().blocks["bad.cloud@1"]
    assert block.package is not None
    assert block.code == ""


def test_req_015_41_a_malformed_file_of_entry_points_stops_nothing(
    locked: Callable[..., LockedProject], site: Path
) -> None:
    """REQ-015-41: One malformed `entry_points.txt` MUST NOT stop a list, a check or a run."""
    project = locked()
    install_fake(site)
    info = site / "zz-1.0.dist-info"
    info.mkdir()
    (info / "METADATA").write_text("Name: zz\nVersion: 1.0\n", "utf-8")
    (info / "entry_points.txt").write_text("[subledger.blocks]\nno equals sign\n", "utf-8")

    listed = project.run("block", "list")
    assert listed.code == 0, listed.stdout
    assert "fake.soften@1" in [line["uses"] for line in listed.envelope["data"]["blocks"]]
    [warning] = listed.envelope["warnings"]
    assert (warning["code"], "cannot be read" in warning["message"]) == ("plugin_skipped", True)
    path = write_pipeline(project.root, softened(project.dataset_id))
    checked = project.run("pipeline", "check", "--file", str(path))
    assert checked.code == 0, checked.stdout
    run_id = _run(project, path)["data"]["run_id"]
    row = '{"date":"2025-01-01","description":"ash memo"}'
    served = project.run("predict", "run", "--task", TASK, "--run", run_id, "--input", row)
    assert served.code in (0, 6), served.stdout  # served; the row may need review
    assert served.envelope["data"]["n_items"] == 1


_BRITTLE: Final = """
import sys
from dataclasses import replace
from importlib.metadata import distribution
from pathlib import Path

from pydantic import model_validator

from subledger.testing.fake_block import SOFTEN, SoftenConfig


class Brittle(SoftenConfig):
    @model_validator(mode="before")
    @classmethod
    def read(cls, data):
        flag = Path(__file__).parents[1] / "fault.txt"
        fault = flag.read_text("utf-8") if flag.exists() else ""
        if fault == "raises":
            raise KeyError("birch memo")
        if fault == "exits":
            sys.exit("birch memo")
        return data


update = {"name": "bad.block", "config_model": Brittle}
BLOCK = replace(SOFTEN, descriptor=SOFTEN.descriptor.model_copy(update=update))
"""


def test_req_015_41_a_config_check_that_fails_names_the_block(
    locked: Callable[..., LockedProject], site: Path
) -> None:
    """REQ-015-41: A fault of a plugin's config check MUST be a V1 fault that names the block, in
    `pipeline check` and when a chain loads."""
    project = locked()
    write_package(
        site,
        "bad_plugin",
        entries={"subledger.blocks": {"bad.block@1": "bad_plugin:BLOCK"}},
        modules={"bad_plugin/__init__.py": _BRITTLE},
    )
    content = softened(project.dataset_id)
    steps = content["steps"]
    assert isinstance(steps, dict)
    steps["soft"]["uses"] = "bad.block@1"
    path = write_pipeline(project.root, content)
    run_id = _run(project, path)["data"]["run_id"]
    words = "the config check of the plugin block bad.block@1 failed."

    for fault in ("raises", "exits"):
        (site / "fault.txt").write_text(fault, "utf-8")
        checked = project.run("pipeline", "check", "--file", str(path))
        assert checked.error_code == "E_PIPELINE_INVALID", checked.stdout
        [error] = checked.envelope["errors"]
        assert error["message"] == f"V1 /steps/soft/config: {words}"
        assert "birch" not in checked.stdout + checked.stderr
        with pytest.raises(SubledgerError) as refused:
            load_predictor(project.root / "runs" / run_id / "artifacts" / "chain")
        assert refused.value.code is ErrorCode.E_PIPELINE_INVALID
        assert words in refused.value.message
        assert "birch" not in refused.value.message
