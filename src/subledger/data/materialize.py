"""The one row selection routine and the files a run trains on (SPEC-006 section 1.7)."""

from collections.abc import Sequence
from pathlib import Path

from subledger.data.models import MaterializedSets, Selection
from subledger.storage.project import Project

__all__ = ["materialize", "select_rows"]


def select_rows(project: Project, task: str, dataset_ids: Sequence[str]) -> Selection:
    """Union the visible rows, dedup, drop label conflicts. Read-only."""
    raise NotImplementedError


def materialize(project: Project, selection: Selection, out_dir: Path) -> MaterializedSets:
    """Write `train.parquet` and `dev.parquet` with exactly the selected rows."""
    raise NotImplementedError
