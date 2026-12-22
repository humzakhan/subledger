"""REQ-006-19. All data is synthetic."""

from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.data import materialize, select_rows
from subledger.testing.project import DatasetRow, make_project, write_dataset
from subledger.testing.splits import write_split_pair

TASK = "classify-expense"


def _row(split: str, text: str, label: str = "meals") -> DatasetRow:
    return DatasetRow(split, {"description": text}, {"category": label})


def test_req_006_19_materialize_rules(tmp_path: Path) -> None:
    """REQ-006-19: train and dev only, one place for dedup and conflicts, the same Selection in
    any ID order, byte-identical files, and dataset_changed with no output."""
    project = make_project(tmp_path)
    first = write_dataset(
        project, TASK, [_row("train", "alder"), _row("train", "birch"), _row("dev", "cedar")]
    )
    second = write_dataset(
        project,
        TASK,
        [_row("train", "alder"), _row("train", "birch", "travel"), _row("train", "elm")],
    )

    selection = select_rows(project, TASK, [first, second])

    assert selection == select_rows(project, TASK, [second, first])
    assert (len(selection.train_ids), len(selection.dev_ids)) == (2, 1)
    assert selection.n_conflicts_dropped == 2
    one = materialize(project, selection, tmp_path / "one")
    two = materialize(project, selection, tmp_path / "two")
    assert one.train_path.read_bytes() == two.train_path.read_bytes()
    assert one.dev_path.read_bytes() == two.dev_path.read_bytes()
    assert (one.n_train, one.n_dev) == (2, 1)
    table = pq.read_table(one.train_path)
    assert table.column("row_id").to_pylist() == list(selection.train_ids)
    pair = write_split_pair(tmp_path / "pair")
    assert table.schema.equals(pq.read_table(pair.train_path).schema)

    # A row of any other split is not read: it neither joins the sets nor causes a conflict.
    other = write_dataset(project, TASK, [_row("train", "alder", "travel")])
    held = project.paths().dataset_dir(TASK, other) / "rows.parquet"
    rows = pq.read_table(held)
    index = rows.column_names.index("split")
    pq.write_table(rows.set_column(index, "split", pa.array(["holdout"])), held)
    visible = select_rows(project, TASK, [first, other])
    assert (len(visible.train_ids), len(visible.dev_ids)) == (2, 1)
    assert visible.n_conflicts_dropped == 0

    path = project.paths().dataset_dir(TASK, second) / "rows.parquet"
    path.write_bytes(path.read_bytes() + b"x")
    with pytest.raises(SubledgerError) as caught:
        materialize(project, selection, tmp_path / "three")
    assert caught.value.code is ErrorCode.E_VALIDATION
    assert "dataset_changed" in caught.value.message
    assert not (tmp_path / "three").exists()
