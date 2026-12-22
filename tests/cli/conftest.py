"""Run the CLI in process and build throwaway projects. All data is synthetic."""

import csv
import datetime as dt
import json
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from subledger.cli.main import main
from subledger.testing.project import make_project

TASK = "tag-memo"
N_ROWS = 400
# Payee names without digits: the holdout needs `gate.min_units` distinct payees.
_SHOPS = ("ash", "birch", "cedar", "dune", "elm", "fir", "gale", "holm", "iris", "jade", "kelp")
FIRST_HOLDOUT_ROW = 340  # a time split of 70/15/15 puts the newest 15 percent in the holdout


@dataclass(frozen=True)
class Result:
    code: int
    stdout: str
    stderr: str

    @property
    def envelope(self) -> dict[str, Any]:
        assert self.stdout.endswith("\n")
        assert self.stdout.count("\n") == 1, "stdout must be one envelope line"
        return json.loads(self.stdout)

    @property
    def error_code(self) -> str | None:
        errors = self.envelope["errors"]
        return errors[0]["code"] if errors else None


Cli = Callable[..., Result]


@dataclass(frozen=True)
class LockedProject:
    root: Path
    dataset_id: str
    cli: Cli
    carve: Result  # the `data carve` that locked the holdout

    def run(self, *args: str) -> Result:
        return self.cli(*args, "--project", str(self.root), "--json")

    def start(self) -> str:
        result = self.run("run", "start", "--task", TASK, "--dataset", self.dataset_id)
        assert result.code == 0, result.stdout
        return result.envelope["data"]["run_id"]


@pytest.fixture
def cli(capfd: pytest.CaptureFixture[str]) -> Cli:
    def run(*args: str) -> Result:
        capfd.readouterr()
        code = main(list(args))
        captured = capfd.readouterr()
        return Result(code, captured.out, captured.err)

    return run


@pytest.fixture
def cli_process() -> Cli:
    """A real `python -m subledger` process."""

    def run(*args: str) -> Result:
        done = subprocess.run(
            [sys.executable, "-m", "subledger", *args], capture_output=True, check=False
        )
        return Result(done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8"))

    return run


def task_yaml(labels: Sequence[str], privacy_class: str) -> str:
    """A classify task over `date` and `description`."""
    names = ", ".join(labels)
    return f"""spec_version: 1
name: {TASK}
version: 1
shape: classify
description: Tag a synthetic memo line.
shape_config:
  label_field: category
  text_fields: [description]
  labels: [{names}]
  payee_field: description
input_schema:
  type: object
  additionalProperties: false
  required: [date, description]
  properties:
    date: {{type: string, format: date}}
    description: {{type: string, minLength: 1}}
output_schema:
  type: object
  additionalProperties: false
  required: [category]
  properties:
    category: {{type: string, enum: [{names}]}}
metric:
  primary: macro_f1
  secondary: [accuracy]
  scored_fields: [category]
gate:
  floors: {{macro_f1: 0.5, accuracy_at_coverage: 0.5}}
  baseline_margin: 0.0
  coverage: 0.5
  max_accepted_error: 0.1
  min_holdout_rows: 20
  min_units: 5
split: {{method: time, train: 70, dev: 15, holdout: 15, time_field: date}}
privacy: {{class: {privacy_class}}}
"""


def write_task(root: Path, labels: Sequence[str], privacy_class: str) -> None:
    directory = root / "tasks" / TASK
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "task.yaml").write_text(
        task_yaml(labels, privacy_class), encoding="utf-8", newline="\n"
    )


def write_csv(
    path: Path, labels: Sequence[str], holdout_marker: str = "", extra_header: str = ""
) -> None:
    """One row per day. `holdout_marker` is put in the text of the newest rows only."""
    start = dt.date(2024, 1, 1)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        header = ["date", "description", "category"]
        writer.writerow([*header, extra_header] if extra_header else header)
        for i in range(N_ROWS):
            label = labels[i % len(labels)]
            marker = holdout_marker if i >= FIRST_HOLDOUT_ROW else ""
            day = (start + dt.timedelta(days=i)).isoformat()
            row = [day, f"{label} {_SHOPS[i % len(_SHOPS)]} memo {marker}".strip(), label]
            writer.writerow([*row, "x"] if extra_header else row)


def carve_project(  # noqa: PLR0913 - one keyword per setting a test varies
    cli: Cli,
    tmp_path: Path,
    mode: Sequence[str],
    *,
    name: str = "demo",
    labels: Sequence[str] = ("alpha", "bravo"),
    privacy_class: str = "local_only",
    holdout_marker: str = "",
    extra_header: str = "",
) -> tuple[Path, Result]:
    """Make a project with one task and carve it. `mode` is `("--json",)` or `()`."""
    root = make_project(tmp_path, name=name).root
    write_task(root, labels, privacy_class)
    source = tmp_path / "rows.csv"
    write_csv(source, labels, holdout_marker, extra_header)
    result = cli(
        "data", "carve", "--task", TASK, str(source), "--provenance", "synthetic",
        "--project", str(root), *mode,
    )  # fmt: skip
    assert result.code == 0, result.stdout
    return root, result


@pytest.fixture
def locked(tmp_path: Path, cli: Cli) -> Callable[..., LockedProject]:
    """Make a project with one task whose holdout is carved and locked."""

    def build(
        *,
        name: str = "demo",
        labels: Sequence[str] = ("alpha", "bravo"),
        privacy_class: str = "local_only",
        holdout_marker: str = "",
        extra_header: str = "",
    ) -> LockedProject:
        root, result = carve_project(
            cli,
            tmp_path,
            ("--json",),
            name=name,
            labels=labels,
            privacy_class=privacy_class,
            holdout_marker=holdout_marker,
            extra_header=extra_header,
        )
        return LockedProject(root, result.envelope["data"]["ds_id"], cli, result)

    return build
