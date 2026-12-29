"""A chain holds built-in blocks and built-in predictors only. All data is synthetic."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from subledger.backends.base import MANIFEST_FILE, verify_manifest
from subledger.backends.registry import load_predictor
from subledger.backends.threshold import Decision
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import sha256_file
from subledger.pipelines.builtin import apply as apply_family
from subledger.pipelines.chain import CHAIN_FILE, freeze_chain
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

_THRESHOLD = ThresholdValue(
    Decision(threshold=0.5, max_accepted_error="0.1", n_dev=1, dev_accepted=1, dev_errors=0), 1
)


def _no_training(step: str, method: str, params: object, *, folder: str) -> ModelValue:
    raise AssertionError((step, method, params, folder))


def _freeze(tmp_path: Path, *, block: Block, predictor: str = "local-cpu") -> Path:
    member = tmp_path / "model"
    write_artifact(member, "tfidf_logreg", 0.5, LABELS)
    path = member / MANIFEST_FILE
    manifest = json.loads(path.read_bytes())
    path.write_text(json.dumps({**manifest, "predictor": predictor}), "utf-8")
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


def test_req_015_06_foreign_predictor_is_refused(tmp_path: Path) -> None:
    """REQ-015-06: `chain.freeze` refuses a block or a predictor that did not ship."""
    builtin = apply_family.BLOCKS[0]
    foreign = replace(
        builtin,
        descriptor=builtin.descriptor.model_copy(update={"source": "plugin"}),
    )
    for name, block, predictor in (
        ("block", foreign, "local-cpu"),
        ("predictor", builtin, "fake"),  # installed, and not ours
        ("unknown", builtin, "nothing"),
    ):
        folder = tmp_path / name
        folder.mkdir()
        with pytest.raises(SubledgerError) as refused:
            _freeze(folder, block=block, predictor=predictor)
        assert refused.value.code is ErrorCode.E_PIPELINE_INVALID
        assert not (folder / "chain").exists()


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
    verify_manifest(chain)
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
