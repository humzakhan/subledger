from pathlib import Path

import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.shapes.enums import Shape
from subledger.shapes.registry import require_implemented
from subledger.taskspec.loader import load_task_file
from tests.taskspec.conftest import EXAMPLE


def test_req_004_01_shape_values() -> None:
    """`Shape` MUST have exactly the seven values."""
    assert [shape.value for shape in Shape] == [
        "extract",
        "classify",
        "match",
        "detect",
        "transform",
        "explain",
        "custom",
    ]


def test_req_004_04_only_classify_implemented(tmp_path: Path) -> None:
    """`require_implemented` returns Classify and refuses every other shape."""
    descriptor = require_implemented(Shape.CLASSIFY)
    assert descriptor.shape is Shape.CLASSIFY
    assert descriptor.implemented_in == "M0"
    for shape in Shape:
        if shape is Shape.CLASSIFY:
            continue
        with pytest.raises(SubledgerError) as caught:
            require_implemented(shape)
        assert caught.value.code is ErrorCode.E_SHAPE_NOT_IMPLEMENTED
        assert "later" in caught.value.message

    # The loader calls `require_implemented`.
    path = tmp_path / "classify-expense" / "task.yaml"
    path.parent.mkdir()
    text = EXAMPLE.read_text(encoding="utf-8")
    assert text.count("shape: classify") == 1
    path.write_text(
        text.replace("shape: classify", "shape: extract"), encoding="utf-8", newline="\n"
    )
    with pytest.raises(SubledgerError) as refused:
        load_task_file(path)
    assert refused.value.code is ErrorCode.E_SHAPE_NOT_IMPLEMENTED
