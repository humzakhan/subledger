"""A pipeline sent as text. All data is synthetic."""

from pathlib import Path
from typing import BinaryIO

import pytest

from subledger.api.models import pipeline_bytes
from subledger.core import ErrorCode, SubledgerError
from subledger.pipelines.checker import check_pipeline, read_document
from subledger.pipelines.registry import BUILTIN_BLOCKS
from subledger.shapes.enums import Shape
from tests.pipelines.conftest import document, write_pipeline


def _open(name: str) -> BinaryIO:
    return Path(name).open("rb")


def _hash(data: bytes) -> str:
    return check_pipeline(read_document(data), Shape.CLASSIFY, BUILTIN_BLOCKS).pipeline_hash


def test_req_015_34_text_equals_file(tmp_path: Path) -> None:
    """REQ-015-34: `pipeline.check` and `pipeline.run` MUST take a pipeline as text through MCP,
    MUST give the plan hash of the equal file, and MUST refuse both or neither with
    `E_VALIDATION`."""
    path = write_pipeline(tmp_path, document())
    text = path.read_text("utf-8")

    from_file = pipeline_bytes(str(path), None, _open)
    assert _hash(pipeline_bytes(None, text, _open)) == _hash(from_file)

    too_long = text + "#" * 1_048_576
    for file, given in ((str(path), text), (None, None), (None, too_long)):
        with pytest.raises(SubledgerError) as caught:
            pipeline_bytes(file, given, _open)
        assert caught.value.code is ErrorCode.E_VALIDATION
