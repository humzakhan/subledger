from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.data import CarveRequest, ImportRequest, carve
from subledger.data.corrections import correct
from subledger.data.later_import import import_rows
from subledger.data.profile import profile_source
from subledger.taskspec.loader import load_task_file
from subledger.testing.project import make_project, synthetic_rows, write_csv, write_task


def test_req_005_22_float_rejected_on_new_paths(tmp_path: Path) -> None:
    """REQ-005-22: Each new data input path that takes money (`data import`, `data correct`,
    `data profile`) MUST reject a float `amount_minor` with `E_MONEY_FLOAT` or a quarantine
    reason, and MUST NOT round it."""
    task = "classify-expense"
    project = make_project(tmp_path)
    write_task(project)
    carve(
        project,
        CarveRequest(
            task=task,
            file=write_csv(tmp_path / "rows.csv", synthetic_rows(40)),
            provenance="synthetic",
        ),
        scorer_hash="sc_stub",
        environ={},
    )
    source = tmp_path / "float.parquet"
    columns = {
        "date": ["2025-01-01"],
        "description": ["synthetic float row"],
        "amount": pa.array([10.5], type=pa.float64()),
        "currency": ["USD"],
        "category": ["meals"],
    }
    pq.write_table(pa.table(columns), source)
    spec = load_task_file(project.paths().task_dir(task) / "task.yaml")
    request = ImportRequest(task=task, file=source, provenance="synthetic")
    before = sorted(project.root.rglob("*.parquet"))

    for path in (
        lambda: import_rows(project, request, environ={}),
        lambda: profile_source(project, spec, source),
        lambda: correct(
            project,
            task,
            "row_0000000000000000",
            {"category": "meals", "fee": {"amount_minor": 10.0, "currency": "USD"}},
        ),
    ):
        with pytest.raises(SubledgerError) as caught:
            path()
        assert caught.value.code is ErrorCode.E_MONEY_FLOAT
    assert sorted(project.root.rglob("*.parquet")) == before
    assert not (project.root / "data" / task / "correction_queue.jsonl").exists()
