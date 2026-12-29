"""A carved synthetic project with 14 months of rows, and a two-entry candidate file."""

import csv
import datetime as dt
from pathlib import Path

import pytest

from subledger.testing.project import make_project
from tests.cli.conftest import TASK, Cli, LockedProject, cli, write_task

__all__ = ["HOLDOUT_MARKER", "cli", "months_project"]

HOLDOUT_MARKER = "zzfinal"
_PER_MONTH = 60
_N_ROWS = 14 * _PER_MONTH
_FIRST_MARKED = _N_ROWS * 85 // 100  # a time split of 70/15/15 holds out the newest 15 percent
_SHOPS = ("ash", "birch", "cedar", "dune", "elm", "fir", "gale", "holm", "iris", "jade", "kelp")


def _write_rows(path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["date", "description", "category"])
        for i in range(_N_ROWS):
            year, month = divmod(i // _PER_MONTH, 12)
            label = ("alpha", "bravo")[i % 2]
            marker = HOLDOUT_MARKER if i >= _FIRST_MARKED else ""
            day = dt.date(2023 + year, month + 1, 1 + i % 28).isoformat()
            text = f"{label} {_SHOPS[i % len(_SHOPS)]} memo {i} {marker}".strip()
            writer.writerow([day, text, label])


@pytest.fixture
def months_project(tmp_path: Path, cli: Cli) -> LockedProject:
    root = make_project(tmp_path, name="demo").root
    write_task(root, ("alpha", "bravo"), "local_only")
    source = tmp_path / "rows.csv"
    _write_rows(source)
    carve = cli(
        "data", "carve", "--task", TASK, str(source), "--provenance", "synthetic",
        "--project", str(root), "--json",
    )  # fmt: skip
    assert carve.code == 0, carve.stdout
    (root / "candidates.yaml").write_text(
        "runs:\n- name: linear\n- name: lookup\n  lookup_first: true\n", encoding="utf-8"
    )
    return LockedProject(root, carve.envelope["data"]["ds_id"], cli, carve)
