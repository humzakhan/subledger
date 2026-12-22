"""The example Classify task file (SPEC-004 section 1.6)."""

import re
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.e2e


def test_req_004_13_example_task_loads_and_parses_equal(
    tmp_path: "Path", repo_root: "Path", example_task_path: "Path"
) -> None:
    """REQ-004-13: The file `tasks/examples/classify-expense/task.yaml` MUST load with
    `load_task_file` and MUST parse to the same `TaskSpec` as the YAML in SPEC-003 section 1.6.
    """
    # Imported here so a missing loader fails this test, not the collection of the job.
    from subledger.taskspec.loader import load_task_file  # noqa: PLC0415

    spec = (repo_root / "docs" / "spec" / "SPEC-003-task-spec-format.md").read_text("utf-8")
    section = spec[spec.index("### 1.6 Full example") :]
    block = re.search(r"^```yaml\n(.*?)^```$", section, flags=re.M | re.S)
    assert block is not None
    # `name` must equal the directory name, so the spec's copy gets the same one.
    from_spec = tmp_path / "classify-expense" / "task.yaml"
    from_spec.parent.mkdir()
    from_spec.write_bytes(block[1].encode("utf-8"))

    assert example_task_path.read_bytes() == from_spec.read_bytes()
    assert load_task_file(example_task_path) == load_task_file(from_spec)
