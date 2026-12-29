"""Blocks from installed packages (SPEC-015 section 1.9). All packages and data are synthetic."""

import importlib
import json
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, Final

import pytest

from subledger.backends.base import verify_manifest
from subledger.backends.registry import load_predictor
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.privacy import PrivacyPolicy
from subledger.pipelines import plugins
from subledger.pipelines.chain import ChainPredictor
from subledger.pipelines.registry import BUILTIN_BLOCKS, load_blocks
from subledger.surfaces.mcp_calls import call_tool
from subledger.surfaces.mcp_manifest import TOOLS
from subledger.testing.fake_block import install_fake, write_package
from tests.pipelines.conftest import LockedProject, document, write_pipeline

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


def test_req_015_11_a_served_step_is_held_to_the_class_the_task_has_now(
    locked: Callable[..., LockedProject], site: Path
) -> None:
    """REQ-015-11: V9 MUST apply to a served plugin step when the task's class is stricter than
    when the chain was made."""
    project = locked(privacy_class="public")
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
