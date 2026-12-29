"""What a chain may hold, and under which predictor. All data is synthetic."""

import json
import shutil
import sys
from dataclasses import replace
from importlib.metadata import entry_points
from pathlib import Path

import pytest

from subledger.backends.base import MANIFEST_FILE, verify_manifest
from subledger.backends.registry import load_predictor
from subledger.backends.threshold import Decision
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import sha256_file
from subledger.pipelines.builtin import apply as apply_family
from subledger.pipelines.chain import CHAIN_FILE, freeze_chain, load_chain_predictor
from subledger.pipelines.types import (
    COMPARATORS,
    Block,
    BlockContext,
    ChainStep,
    ModelSet,
    ModelValue,
    NoConfig,
    Record,
    Table,
    ThresholdValue,
)
from tests.scoring.conftest import LABELS, write_artifact

if sys.platform == "win32":
    import _winapi

_THRESHOLD = ThresholdValue(
    Decision(threshold=0.5, max_accepted_error="0.1", n_dev=1, dev_accepted=1, dev_errors=0), 1
)


def _no_training(step: str, method: str, params: object, *, folder: str) -> ModelValue:
    raise AssertionError((step, method, params, folder))


def _freeze(
    tmp_path: Path, *, block: Block, predictor: str = "local-cpu", joined: bool = False
) -> Path:
    member = tmp_path / "model"
    write_artifact(member, "majority", 0.5, LABELS)
    model = member / "majority.json"  # a real model, so that the untouched chain loads
    model.write_text(json.dumps({"label": LABELS[0], "share_num": 1, "share_den": 1}), "utf-8")
    path = member / MANIFEST_FILE
    manifest = json.loads(path.read_bytes())
    listed = {"path": model.name, "sha256": sha256_file(model), "bytes": model.stat().st_size}
    manifest["files"].append(listed)
    path.write_text(json.dumps({**manifest, "predictor": predictor}), "utf-8")
    if joined:
        _name_sibling(member, predictor)
    out = tmp_path / "chain"
    context = BlockContext(
        "chain", 1, "category", tuple(LABELS), "0.1", "dh_x", Table(()), out, _no_training
    )
    output = Table(
        (Record("r1", "dev", {"label": LABELS[0], "confidence": 0.9}, None),),
        (ChainStep("output", block, NoConfig(), "rows", {"model": "model"}),),
        {"model": ModelValue("model", member)},
    )
    baselines = ModelSet(tuple(ModelValue(name, member) for name in COMPARATORS))
    freeze_chain(context, output, _THRESHOLD, baselines)
    return out


def _name_sibling(member: Path, predictor: str) -> None:
    """Make `member` a joined model: `members.json` names a folder beside it."""
    other = member.parent / "other"
    shutil.copytree(member, other)
    digest = sha256_file(other / MANIFEST_FILE)
    content = json.dumps({"model": {"rung": "other", "manifest_sha256": digest}}).encode()
    named = member / "members.json"
    named.write_bytes(content)
    path = member / MANIFEST_FILE
    manifest = json.loads(path.read_bytes())
    listed = {"path": named.name, "sha256": sha256_file(named), "bytes": len(content)}
    manifest["files"].append(listed)
    path.write_text(json.dumps({**manifest, "predictor": predictor}), "utf-8")


@pytest.mark.parametrize("predictor", ["lookup-first", "blend"])
def test_req_015_06_a_joined_model_is_refused(tmp_path: Path, predictor: str) -> None:
    """REQ-015-06: `chain.freeze` refuses a model that answers with folders beside it, which a
    chain does not copy."""
    with pytest.raises(SubledgerError) as refused:
        _freeze(tmp_path, block=apply_family.BLOCKS[0], predictor=predictor, joined=True)
    assert refused.value.code is ErrorCode.E_PIPELINE_INVALID
    assert "joined model" in str(refused.value.message)
    assert not (tmp_path / "chain").exists()


def test_req_015_06_foreign_predictor_is_refused(tmp_path: Path) -> None:
    """REQ-015-06, as REQ-015-42 replaces it: `chain.freeze` refuses a block that the core did
    not register and a predictor that is not installed. Another installed predictor freezes only
    as `chain-unvetted`."""
    builtin = apply_family.BLOCKS[0]
    foreign = replace(
        builtin,
        descriptor=builtin.descriptor.model_copy(update={"source": "plugin"}),
    )
    for name, block, predictor in (
        ("block", foreign, "local-cpu"),
        ("unknown", builtin, "nothing"),
        ("nested", builtin, "chain"),
    ):
        folder = tmp_path / name
        folder.mkdir()
        with pytest.raises(SubledgerError) as refused:
            _freeze(folder, block=block, predictor=predictor)
        assert refused.value.code is ErrorCode.E_PIPELINE_INVALID
        assert not (folder / "chain").exists()

    for name, predictor, expected in (
        ("ours", "local-cpu", "chain"),
        ("theirs", "fake", "chain-unvetted"),  # installed, and not ours
    ):
        folder = tmp_path / name
        folder.mkdir()
        chain = _freeze(folder, block=builtin, predictor=predictor)
        assert verify_manifest(chain).predictor == expected


def test_req_015_06_every_shipped_predictor_is_built_in(tmp_path: Path) -> None:
    """REQ-015-06: every predictor that ships can be a member. The two chain predictors
    are left out: chains do not nest. `fake` is for tests."""
    shipped = sorted(
        point.name
        for point in entry_points(group="subledger.predictors")
        if point.value.startswith("subledger.")
        and not point.value.startswith("subledger.testing.")
        and point.name not in {"chain", "chain-unvetted"}
    )
    assert {"blend", "lookup-first"} <= set(shipped)
    for name in shipped:
        folder = tmp_path / name
        folder.mkdir()
        assert _freeze(folder, block=apply_family.BLOCKS[0], predictor=name).is_dir()


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (b"apply.classifier@1", b"apply.nothing@1"),
        (b'"config":{}', b'"config":{"unknown":1}'),
        (b'"models":{"model":"model"}', b'"models":{}'),
    ],
    ids=["block", "config", "ports"],
)
def test_req_015_06_the_loader_refuses_a_foreign_block(
    tmp_path: Path, old: bytes, new: bytes
) -> None:
    """A rewritten chain is not loaded, though its hashes match: `E_VALIDATION`."""
    chain = _freeze(tmp_path, block=apply_family.BLOCKS[0])
    load_predictor(chain)  # so that only the edit below can be the cause
    content = chain / CHAIN_FILE
    assert old in content.read_bytes()
    content.write_bytes(content.read_bytes().replace(old, new))
    path = chain / MANIFEST_FILE
    manifest = json.loads(path.read_bytes())
    for entry in manifest["files"]:
        entry["sha256"] = sha256_file(chain / entry["path"])
        entry["bytes"] = (chain / entry["path"]).stat().st_size
    path.write_text(json.dumps(manifest), "utf-8")
    verify_manifest(chain)

    with pytest.raises(SubledgerError) as refused:
        load_predictor(chain)
    assert refused.value.code is ErrorCode.E_VALIDATION


def test_req_015_06_the_loader_refuses_steps_changed_after_the_check(tmp_path: Path) -> None:
    """The steps are read again after the directory was verified, so they are compared again."""
    chain = _freeze(tmp_path, block=apply_family.BLOCKS[0])
    manifest = verify_manifest(chain)
    load_chain_predictor(chain, manifest)
    path = chain / CHAIN_FILE
    path.write_bytes(path.read_bytes() + b" ")  # still a valid chain file

    with pytest.raises(SubledgerError) as refused:
        load_chain_predictor(chain, manifest)
    assert refused.value.code is ErrorCode.E_VALIDATION


def test_req_015_06_the_loader_refuses_a_foreign_predictor(tmp_path: Path) -> None:
    """A chain rewritten to hold another installed predictor is not loaded."""
    chain = _freeze(tmp_path, block=apply_family.BLOCKS[0])
    load_predictor(chain)
    member = chain / "members" / "model" / MANIFEST_FILE
    member.write_text(json.dumps({**json.loads(member.read_bytes()), "predictor": "fake"}), "utf-8")
    path = chain / MANIFEST_FILE
    manifest = json.loads(path.read_bytes())
    manifest["members"][0]["manifest_sha256"] = sha256_file(member)
    path.write_text(json.dumps(manifest), "utf-8")
    verify_manifest(chain)

    with pytest.raises(SubledgerError) as refused:
        load_predictor(chain)
    assert refused.value.code is ErrorCode.E_VALIDATION


def _link_folder(link: Path, target: Path) -> None:
    """A junction on Windows, which needs no privilege, else a symbolic link."""
    if sys.platform == "win32":
        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


@pytest.mark.parametrize("folder", ["members/model", "members"])
def test_req_015_05_a_linked_member_is_refused(tmp_path: Path, folder: str) -> None:
    """REQ-015-05: the same bytes behind a link are refused: a link can lead out of the run."""
    chain = _freeze(tmp_path, block=apply_family.BLOCKS[0])
    verify_manifest(chain)
    moved = tmp_path / "moved"
    (chain / folder).rename(moved)
    _link_folder(chain / folder, moved)

    with pytest.raises(SubledgerError, match="artifact_hash_mismatch"):
        verify_manifest(chain)
