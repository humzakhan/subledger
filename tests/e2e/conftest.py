"""Shared fixtures of the end-to-end flow (SPEC-004 section 1.6). All data here is synthetic.

The public interface of this directory. Request the fixtures by name:

- `repo_root`: the repository root.
- `example_task_path`: `tasks/examples/classify-expense/task.yaml`.
- `make_workspace(name)`: a `Workspace`, an empty directory tree with its own project path,
  protected store and HOME, so two workspaces share nothing.
- `workspace`: one `Workspace`, named `flow`.

`Workspace.generate` runs the synthetic generator, `Workspace.cli` runs the real CLI as a
subprocess with `--json`, and `Workspace.run_flow` runs the whole flow of section 1.6. Import the
types only under `TYPE_CHECKING` (`from tests.e2e.conftest import Workspace`).
"""

import json
import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest
from pydantic import JsonValue

from subledger.core.envelope import Envelope

REPO_ROOT = Path(__file__).resolve().parents[2]
TASK_NAME = "classify-expense"
EXAMPLE_TASK = REPO_ROOT / "tasks" / "examples" / TASK_NAME / "task.yaml"


@dataclass(frozen=True, slots=True)
class CliResult:
    """One finished `subledger` subprocess."""

    argv: tuple[str, ...]
    exit_code: int
    stdout: str
    stderr: str

    @property
    def envelope(self) -> Envelope:
        """The one JSON line on stdout (REQ-013-03)."""
        return Envelope.model_validate_json(self.stdout)

    @property
    def data(self) -> dict[str, JsonValue]:
        data = self.envelope.data
        assert isinstance(data, dict), f"{self.argv}: data is not an object: {self.stderr}"
        return data

    @property
    def error_codes(self) -> list[str]:
        return [str(item.code) for item in self.envelope.errors]

    @property
    def warning_codes(self) -> list[str]:
        return [str(item.code) for item in self.envelope.warnings]

    def expect(self, *exit_codes: int) -> "CliResult":
        """Fail with the command's own output when the exit code is none of `exit_codes`."""
        assert self.exit_code in exit_codes, (
            f"{' '.join(self.argv)} exited {self.exit_code}\n{self.stdout}\n{self.stderr}"
        )
        return self


@dataclass(frozen=True, slots=True)
class FlowResult:
    """The commands of one full flow, in order, and the IDs they passed to each other."""

    init: CliResult
    carve: CliResult
    run: CliResult
    evaluation: CliResult
    predict: CliResult
    promote: CliResult
    dataset_id: str
    run_id: str
    predict_inputs: list[dict[str, JsonValue]]

    @property
    def commands(self) -> list[CliResult]:
        return [self.init, self.carve, self.run, self.evaluation, self.predict, self.promote]


@dataclass(frozen=True, slots=True)
class Workspace:
    """An isolated place for one flow. Nothing in it exists before the flow creates it.

    `task_file` is the task that `init_project` copies in. Replace it (`dataclasses.replace`)
    to run a variant of the example task. `model_cache` is the weights cache of the commands;
    without it they see no `SUBLEDGER_MODEL_CACHE`. `timeout_s` bounds one command.
    """

    root: Path
    task_file: Path = EXAMPLE_TASK
    model_cache: Path | None = None
    timeout_s: int = 600

    @property
    def project(self) -> Path:
        return self.root / "project"

    @property
    def protected(self) -> Path:
        return self.root / "protected"

    @property
    def source_csv(self) -> Path:
        """The import file. `data carve` moves it into the protected store."""
        return self.root / "source" / "transactions.csv"

    def environment(self) -> dict[str, str]:
        """The subprocess environment: private HOME and protected store, single-thread math."""
        env = {k: v for k, v in os.environ.items() if not k.startswith("SUBLEDGER_")}
        home = self.root / "home"
        env["HOME"] = str(home)
        env["XDG_DATA_HOME"] = str(home / "share")
        env["SUBLEDGER_PROTECTED_HOME"] = str(self.protected)
        if self.model_cache is not None:
            env["SUBLEDGER_MODEL_CACHE"] = str(self.model_cache)
        env.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
        return env

    def cli(self, *args: str) -> CliResult:
        """Run `python -m subledger <args> --json` as a subprocess, from the workspace root.

        `--project` is added for every command except `project init` (which takes the path).
        """
        options = ["--json"]
        if args[:2] != ("project", "init"):
            options += ["--project", str(self.project)]
        argv = (*args, *options)
        done = subprocess.run(
            [sys.executable, "-m", "subledger", *argv],
            cwd=self.root,
            env=self.environment(),
            capture_output=True,
            text=True,
            check=False,
            timeout=self.timeout_s,
        )
        return CliResult(("subledger", *argv), done.returncode, done.stdout, done.stderr)

    def generate(self, *args: str, out: Path | None = None) -> Path:
        """Run `python -m tools.synth_classify --out <out> <args>` and return the path."""
        target = out or self.source_csv
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [sys.executable, "-m", "tools.synth_classify", "--out", str(target), *args],
            cwd=REPO_ROOT,
            check=True,
        )
        return target

    def init_project(self) -> CliResult:
        """`project init`, then copy the example task into the project."""
        result = self.cli("project", "init", str(self.project)).expect(0)
        task_dir = self.project / "tasks" / TASK_NAME
        task_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(self.task_file, task_dir / "task.yaml")
        return result

    def carve(self) -> CliResult:
        """`data carve` of `source_csv` as synthetic data (a person does this for real data)."""
        return self.cli(
            "data", "carve", "--task", TASK_NAME, str(self.source_csv), "--provenance", "synthetic"
        ).expect(0)

    def run_flow(self) -> FlowResult:
        """Run the flow of SPEC-004 section 1.6 and return every command.

        Writes the generator's default CSV to `source_csv` unless a test put a file there first.
        Exit codes are checked up to `run start`; the caller judges the rest.
        """
        self.root.mkdir(parents=True, exist_ok=True)
        if not self.source_csv.exists():
            self.generate()
        lines = self.source_csv.read_text(encoding="utf-8").splitlines()[1:4]
        inputs = [_model_input(line) for line in lines]
        input_file = self.root / "predict_inputs.json"
        input_file.write_text(json.dumps(inputs), encoding="utf-8")
        init = self.init_project()
        carve = self.carve()
        dataset_id = str(carve.data["ds_id"])
        run = self.cli("run", "start", "--task", TASK_NAME, "--dataset", dataset_id).expect(0)
        run_id = str(run.data["run_id"])
        target = ("--task", TASK_NAME, "--run", run_id)
        return FlowResult(
            init=init,
            carve=carve,
            run=run,
            evaluation=self.cli("eval", "run", *target),
            predict=self.cli("predict", "run", *target, "--file", str(input_file)),
            promote=self.cli("model", "promote", *target),
            dataset_id=dataset_id,
            run_id=run_id,
            predict_inputs=inputs,
        )


def _model_input(line: str) -> dict[str, JsonValue]:
    """One generator line as an object of the task's `input_schema` (money in minor units)."""
    day, description, amount, currency, _label = line.split(",")
    units, cents = amount.split(".")
    money: dict[str, JsonValue] = {
        "amount_minor": int(units) * 100 + int(cents),
        "currency": currency,
    }
    return {"date": day, "description": description, "amount": money}


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture(scope="session")
def example_task_path() -> Path:
    return EXAMPLE_TASK


@pytest.fixture
def make_workspace(tmp_path: Path) -> Callable[[str], Workspace]:
    def make(name: str) -> Workspace:
        root = tmp_path / name
        root.mkdir()
        return Workspace(root)

    return make


@pytest.fixture
def workspace(make_workspace: Callable[[str], Workspace]) -> Workspace:
    return make_workspace("flow")
