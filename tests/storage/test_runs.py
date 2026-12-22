"""REQ-001-21. All data is synthetic."""

import json
import sys
from pathlib import Path

import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.storage import RunStore
from subledger.testing.project import make_project


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no POSIX mode bits")
def test_req_001_21_config_written_once_read_only_and_key_rules(tmp_path: Path) -> None:
    """REQ-001-21: config.json is written once, mode 0444, holds no absolute path, and an
    idempotency key returns the record or raises E_IDEMPOTENCY_CONFLICT."""
    project = make_project(tmp_path)
    store = RunStore(project)

    first = store.create("classify-expense", {"seed": 1, "dataset_ids": ["ds_a"]}, "key-1")
    path = first.run_dir / "config.json"
    written = path.read_bytes()

    assert first.run_dir == project.paths().run_dir(first.run_id)
    assert path.stat().st_mode & 0o777 == 0o444
    assert json.loads(written) == {"seed": 1, "dataset_ids": ["ds_a"]}
    again = store.create("classify-expense", {"dataset_ids": ["ds_a"], "seed": 1}, "key-1")
    assert again == first
    assert path.read_bytes() == written
    assert store.get(first.run_id) == first
    assert store.list("classify-expense") == [first]

    with pytest.raises(SubledgerError) as conflict:
        store.create("classify-expense", {"seed": 2, "dataset_ids": ["ds_a"]}, "key-1")
    assert conflict.value.code is ErrorCode.E_IDEMPOTENCY_CONFLICT
    with pytest.raises(SubledgerError) as absolute:
        store.create("classify-expense", {"nested": [{"x": str(tmp_path)}]}, None)
    assert absolute.value.code is ErrorCode.E_VALIDATION
    assert len(store.list()) == 1
