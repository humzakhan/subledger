"""The task template (SPEC-003 section 1.4)."""

from pathlib import Path

import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.shapes.enums import Shape
from subledger.taskspec.loader import load_task_file
from subledger.taskspec.template import render_template


def test_req_003_24_classify_template_loads(tmp_path: Path) -> None:
    """REQ-003-24: the Classify template loads, and every other shape is refused."""
    for name in ("my-task", "true", "null"):  # YAML must not read a name as anything but text
        path = tmp_path / name / "task.yaml"
        path.parent.mkdir()
        path.write_text(render_template(Shape.CLASSIFY, name), encoding="utf-8", newline="\n")
        assert load_task_file(path).name == name

    for shape in Shape:
        if shape is Shape.CLASSIFY:
            continue
        with pytest.raises(SubledgerError) as refused:
            render_template(shape, "my-task")
        assert refused.value.code is ErrorCode.E_SHAPE_NOT_IMPLEMENTED

    with pytest.raises(SubledgerError) as bad:
        render_template(Shape.CLASSIFY, 'x"\ninjected: 1')
    assert bad.value.code is ErrorCode.E_VALIDATION
