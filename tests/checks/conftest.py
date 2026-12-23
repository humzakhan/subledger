"""Synthetic Classify task for the checks tests."""

from pathlib import Path

import pytest

from subledger.api.context import load_task
from subledger.taskspec.models import TaskSpec
from subledger.testing.project import make_project, write_task


@pytest.fixture
def task(tmp_path: Path) -> TaskSpec:
    project = make_project(tmp_path)
    write_task(project)
    return load_task(project, "classify-expense")
