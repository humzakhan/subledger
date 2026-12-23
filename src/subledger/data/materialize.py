"""The one row selection routine and the files a run trains on (SPEC-006 section 1.7)."""

from collections.abc import Sequence
from pathlib import Path

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.fsio import atomic_write_bytes
from subledger.core.ids import content_id, sha256_bytes
from subledger.data.corrections import Correction, read_corrections
from subledger.data.models import MaterializedSets, Selection
from subledger.storage.parquet import ColumnKind, parquet_bytes, read_parquet
from subledger.storage.project import Project

__all__ = ["materialize", "select_rows", "selected_rows"]


def _changed() -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, "dataset_changed: a dataset file differs.")


def _rows(content: bytes, columns: list[str]) -> list[dict[str, str]]:
    table = read_parquet(content, columns)
    return [{name: str(row[name]) for name in columns} for row in table.rows]


def select_rows(project: Project, task: str, dataset_ids: Sequence[str]) -> Selection:
    """Union the visible rows, dedup, apply corrections, drop label conflicts. Read-only.

    A row that two datasets put in different splits counts as dev, so it is never trained on.
    An applied correction supersedes its source row and keeps its split (REQ-006-26).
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
    rows = _corrected(rows, read_corrections(project, task))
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


def _corrected(
    rows: dict[str, tuple[str, str, str]], corrections: Sequence[Correction]
) -> dict[str, tuple[str, str, str]]:
    """Replace each source row by its latest correction. `corrections` are oldest first."""
    latest = {item.source_row_id: item for item in corrections if item.source_row_id in rows}
    found = {row_id: row for row_id, row in rows.items() if row_id not in latest}
    for source_row_id, item in sorted(latest.items()):
        split = rows[source_row_id][0]
        if found.get(item.row_id, ("",))[0] == "dev":
            split = "dev"
        found[item.row_id] = (split, item.input_hash, item.label_hash)
    return found


def selected_rows(project: Project, selection: Selection) -> dict[str, dict[str, str]]:
    """The `input_json` and `label_json` of the selected rows, by row ID.

    `E_VALIDATION` (`dataset_changed`) when a dataset file differs from the selected one.
    """
    found: dict[str, dict[str, str]] = {}
    tasks: set[str] = set()
    for ds_id, expected in selection.rows_sha256:
        paths = sorted((project.root / "data").glob(f"*/{ds_id}/rows.parquet"))
        content = paths[0].read_bytes() if len(paths) == 1 else b""
        if sha256_bytes(content) != expected:
            raise _changed()
        tasks.add(paths[0].parent.parent.name)
        for row in _rows(content, ["row_id", "input_json", "label_json"]):
            found[row["row_id"]] = row
    for task in sorted(tasks):
        for item in read_corrections(project, task):
            found.setdefault(
                item.row_id,
                {
                    "row_id": item.row_id,
                    "input_json": item.input_json,
                    "label_json": item.label_json,
                },
            )
    return found


def materialize(project: Project, selection: Selection, out_dir: Path) -> MaterializedSets:
    """Write `train.parquet` and `dev.parquet` with exactly the selected rows."""
    found = selected_rows(project, selection)
    columns: dict[str, ColumnKind] = {
        "row_id": "string",
        "input_json": "string",
        "label_json": "string",
    }
    try:
        files = {
            name: parquet_bytes(columns, [dict(found[row_id]) for row_id in ids], required=True)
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
