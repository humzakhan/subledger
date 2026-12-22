"""The one row selection routine and the files a run trains on (SPEC-006 section 1.7)."""

from collections.abc import Sequence
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.fsio import atomic_write_bytes
from subledger.core.ids import content_id, sha256_bytes
from subledger.data.dataset import parquet_bytes
from subledger.data.models import MaterializedSets, Selection
from subledger.storage.project import Project

__all__ = ["materialize", "select_rows"]


def _changed() -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, "dataset_changed: a dataset file differs.")


def _rows(content: bytes, columns: list[str]) -> list[dict[str, str]]:
    table = pq.read_table(pa.BufferReader(content), columns=columns)  # pyright: ignore[reportUnknownMemberType] - pyarrow has no stubs
    rows: list[dict[str, str]] = table.to_pylist()
    return rows


def select_rows(project: Project, task: str, dataset_ids: Sequence[str]) -> Selection:
    """Union the visible rows, dedup, drop label conflicts. Read-only.

    A row that two datasets put in different splits counts as dev, so it is never trained on.
    """
    ids = tuple(sorted(set(dataset_ids)))
    if not ids:
        raise SubledgerError(ErrorCode.E_VALIDATION, "No dataset was named.")
    hashes: list[tuple[str, str]] = []
    rows: dict[str, tuple[str, str, str]] = {}  # row_id -> (split, input_hash, label_hash)
    for ds_id in ids:
        path = project.paths().dataset_dir(task, ds_id) / "rows.parquet"
        if not path.is_file():
            raise SubledgerError(ErrorCode.E_DATASET_NOT_FOUND, "A dataset does not exist.")
        content = path.read_bytes()
        hashes.append((ds_id, sha256_bytes(content)))
        for row in _rows(content, ["row_id", "split", "input_hash", "label_hash"]):
            if row["split"] not in {"train", "dev"}:
                continue
            split = row["split"]
            if rows.get(row["row_id"], ("",))[0] == "dev":
                split = "dev"
            rows[row["row_id"]] = (split, row["input_hash"], row["label_hash"])
    labels: dict[str, set[str]] = {}
    for _split, input_hash, label_hash in rows.values():
        labels.setdefault(input_hash, set()).add(label_hash)
    kept = {
        row_id: split
        for row_id, (split, input_hash, _label) in rows.items()
        if len(labels[input_hash]) == 1
    }
    train = tuple(sorted(row_id for row_id, split in kept.items() if split == "train"))
    dev = tuple(sorted(row_id for row_id, split in kept.items() if split == "dev"))
    return Selection(
        dataset_ids=ids,
        train_ids=train,
        dev_ids=dev,
        n_conflicts_dropped=len(rows) - len(kept),
        rows_sha256=tuple(hashes),
        dataset_hash=content_id("dh", {"train": list(train), "dev": list(dev)}),
    )


def materialize(project: Project, selection: Selection, out_dir: Path) -> MaterializedSets:
    """Write `train.parquet` and `dev.parquet` with exactly the selected rows."""
    found: dict[str, dict[str, str]] = {}
    for ds_id, expected in selection.rows_sha256:
        paths = sorted((project.root / "data").glob(f"*/{ds_id}/rows.parquet"))
        content = paths[0].read_bytes() if len(paths) == 1 else b""
        if sha256_bytes(content) != expected:
            raise _changed()
        for row in _rows(content, ["row_id", "input_json", "label_json"]):
            found[row["row_id"]] = row
    text = pa.string()
    columns = {"row_id": text, "input_json": text, "label_json": text}
    try:
        files = {
            name: parquet_bytes(columns, [dict(found[row_id]) for row_id in ids])
            for name, ids in (("train", selection.train_ids), ("dev", selection.dev_ids))
        }
    except KeyError as err:
        raise _changed() from err
    out_dir.mkdir(parents=True, exist_ok=True)
    train_path = out_dir / "train.parquet"
    dev_path = out_dir / "dev.parquet"
    atomic_write_bytes(train_path, files["train"])
    atomic_write_bytes(dev_path, files["dev"])
    return MaterializedSets(
        train_path=train_path,
        dev_path=dev_path,
        n_train=len(selection.train_ids),
        n_dev=len(selection.dev_ids),
        dataset_ids=list(selection.dataset_ids),
        dataset_hash=selection.dataset_hash,
        train_sha256=sha256_bytes(files["train"]),
        dev_sha256=sha256_bytes(files["dev"]),
        n_conflicts_dropped=selection.n_conflicts_dropped,
    )
