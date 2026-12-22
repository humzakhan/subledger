"""Build throwaway projects and datasets for tests. All data is synthetic."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from subledger.core.types import JsonValue
from subledger.storage.project import Project

__all__ = ["DatasetRow", "make_project", "write_dataset"]


@dataclass(frozen=True, slots=True)
class DatasetRow:
    """One visible row. `split` is `train` or `dev`."""

    split: str
    input: dict[str, JsonValue]
    label: dict[str, JsonValue]


def make_project(tmp_path: Path, *, name: str = "test") -> Project:
    """Create `tmp_path / name` with its protected home at `tmp_path / "protected"`."""
    raise NotImplementedError


def write_dataset(project: Project, task: str, rows: Sequence[DatasetRow]) -> str:
    """Write a dataset version from visible rows and return its `ds_id`."""
    raise NotImplementedError
