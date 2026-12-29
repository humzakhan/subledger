"""A locked holdout and a finished run for the scorer tests.

SYNTHETIC: every row, label, payee, amount and artifact built here is made up for tests. Rows
marked `real` only exercise the evidence stamp. No client data.
"""

import io
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Final, TextIO, override

import duckdb
import pytest
import yaml
from pydantic import JsonValue

from subledger.backends.base import ArtifactFile, ArtifactManifest
from subledger.core.ids import canonical_json, content_id, sha256_file
from subledger.core.operation import OpResult
from subledger.data.dataset import make_record
from subledger.scoring import console
from subledger.scoring.evaluator import eval_run
from subledger.scoring.models import RUNGS, Report
from subledger.storage.project import Project
from subledger.storage.records import FrozenControls, HoldoutRow, ProtectedControls, Provenance
from subledger.storage.runs import RunStore
from subledger.taskspec.loader import load_task_file, spec_hash
from subledger.testing.project import make_project

TASK: Final = "classify-expense"
LABELS: Final = ["meals", "software", "travel"]
DATASET_ID: Final = "ds_synthetic0001"
# Cut-offs as a carve stores them, for a bench holdout whose first row is dated `holdout_cut`.
CUTOFF: Final = {"dev_cut": "2025-12-01", "holdout_cut": "2026-01-01"}

# Prediction of one rung for one row: `(row number, true label) -> (label, confidence)`.
Guess = Callable[[int, str], tuple[str | None, float]]


def right(_i: int, truth: str) -> tuple[str | None, float]:
    return truth, 0.9


def right_first(n: int) -> Guess:
    """Right for the first `n` rows, then wrong."""
    return lambda i, truth: (truth if i < n else LABELS[(LABELS.index(truth) + 1) % 3], 0.9)


# Environment fields of the synthetic serving artifact (REQ-007-46).
ENVIRONMENT: Final[dict[str, object]] = {
    "library_versions": {"scikit-learn": "0.0-synthetic"},
    "gpu_name": "synthetic-gpu",
    "driver_version": "000.00",
    "seeds": {"split": 7, "train": 11},
}


class FakeTty(io.StringIO):
    """A terminal that answers `typed` to every read and keeps what was shown."""

    def __init__(self, typed: str, on_read: Callable[[], None] | None = None) -> None:
        super().__init__()
        self.typed = typed
        self.on_read = on_read
        self.shown = ""
        self.reads = 0

    @override
    def write(self, s: str, /) -> int:
        self.shown += s
        return len(s)

    @override
    def readline(self, size: int | None = -1, /) -> str:
        self.reads += 1
        if self.on_read is not None:
            self.on_read()
        return self.typed


class NoStdin(io.StringIO):
    """Stands in for stdin: a confirmation must never be read from it."""

    @override
    def read(self, size: int | None = -1, /) -> str:
        raise AssertionError("stdin was read")

    @override
    def readline(self, size: int | None = -1, /) -> str:
        raise AssertionError("stdin was read")


def no_console(name: str, mode: str) -> TextIO:
    raise OSError("tests never open a real terminal")


@pytest.fixture(autouse=True)
def _no_real_console(monkeypatch: pytest.MonkeyPatch) -> None:
    """No scorer test may block on the terminal of the person who runs the suite."""
    monkeypatch.setattr(console, "open_device", no_console)
    # A test worker may have no console window; the probe has its own case.
    shown = console.ConsoleWindow(visible=True, class_name="ConsoleWindowClass")
    monkeypatch.setattr(console, "console_window", lambda: shown)


def payee_name(i: int) -> str:
    """A digit-free synthetic payee name, so `payee_key` keeps it."""
    return "vendor " + "".join("abcdefghij"[int(digit)] for digit in str(i))


def task_document(gate: Mapping[str, JsonValue]) -> dict[str, JsonValue]:
    return {
        "spec_version": 1,
        "name": TASK,
        "version": 1,
        "shape": "classify",
        "description": "Synthetic expense categories for scorer tests.",
        "shape_config": {
            "label_field": "category",
            "text_fields": ["description"],
            "labels": [*LABELS],
            "payee_field": "description",
        },
        "input_schema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["date", "description"],
            "properties": {
                "date": {"type": "string", "format": "date"},
                "description": {"type": "string", "minLength": 1},
            },
        },
        "output_schema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["category"],
            "properties": {"category": {"type": "string", "enum": [*LABELS]}},
        },
        "context": [],
        "checks": [],
        "metric": {
            "primary": "macro_f1",
            "secondary": ["accuracy"],
            "scored_fields": ["category"],
            "ignore_fields": [],
        },
        "gate": dict(gate),
        "split": {"method": "time", "train": 70, "dev": 15, "holdout": 15, "time_field": "date"},
        "limits": {"max_params": 9000000000, "max_latency_ms": 500, "max_memory_mb": 2048},
        "privacy": {"class": "local_only"},
        "teacher": None,
    }


DEFAULT_GATE: Final[dict[str, JsonValue]] = {
    "floors": {"macro_f1": 0.5, "accuracy_at_coverage": 0.5},
    "baseline_margin": 0.0,
    "coverage": 0.5,
    "max_accepted_error": 0.1,
    "min_holdout_rows": 100,
    "min_units": 20,
}


@dataclass
class Stub:
    """A predictor with fixed answers, keyed by the row's description and date."""

    manifest: ArtifactManifest
    answers: dict[bytes, tuple[str | None, float]]

    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]:
        outputs: list[dict[str, JsonValue]] = []
        for row in inputs:
            label, confidence = self.answers[canonical_json(dict(row))]
            output: dict[str, JsonValue] = {"confidence": confidence}
            if label is not None:
                output["label"] = label
            outputs.append(output)
        return outputs


@dataclass
class Bench:
    project: Project
    run_id: str
    run_dir: Path
    rows: list[HoldoutRow]
    predictors: dict[str, Stub] = field(default_factory=dict[str, Stub])
    task: str = TASK
    dataset_hash: str = ""  # of the run's train and dev files

    def evaluate(self, day: int = 2) -> OpResult[Report]:
        clock = datetime(2026, 1, day, tzinfo=UTC)
        return eval_run(
            self.project,
            self.task,
            self.run_id,
            clock=lambda: clock,
            load=lambda directory: self.predictors[directory.name],
        )

    def evaluations(self) -> list[tuple[str, str]]:
        """Return `(run_id, report_id)` of every charged evaluation."""
        db = self.project.protected().connect()
        try:
            found = db.execute("SELECT run_id, report_id FROM holdout_evals ORDER BY seq")
            return [(str(run), str(report)) for run, report in found.fetchall()]
        finally:
            db.close()

    def task_file(self) -> Path:
        return self.project.paths().task_dir(TASK) / "task.yaml"

    def set_gate(self, gate: Mapping[str, JsonValue]) -> None:
        self.task_file().write_text(yaml.safe_dump(task_document(gate)), "utf-8")


def write_artifact(  # noqa: PLR0913 - a test builder; each option is one manifest field
    directory: Path,
    rung: str,
    threshold: float | None,
    labels: Sequence[str],
    environment: Mapping[str, object] | None = None,
    *,
    dataset_hash: str = "synthetic",
) -> ArtifactManifest:
    """Write `decision.json` and a manifest that lists its real digest."""
    directory.mkdir(parents=True, exist_ok=True)
    decision = directory / "decision.json"
    decision.write_bytes(
        canonical_json(
            {
                "threshold": threshold,
                "max_accepted_error": "0.1",
                "n_dev": 10,
                "dev_accepted": 10 if threshold is not None else 0,
                "dev_errors": 0,
            }
        )
    )
    trained_on = {"dataset_hash": dataset_hash, "n_train": 1, "n_dev": 10, "dev_correct": 10}
    fields = _manifest_fields(decision, rung, labels) | {"trained_on": trained_on}
    manifest = ArtifactManifest.model_validate({**(environment or {}), **fields})
    (directory / "manifest.json").write_bytes(canonical_json(manifest.model_dump(mode="json")))
    return manifest


def _manifest_fields(decision: Path, rung: str, labels: Sequence[str]) -> dict[str, object]:
    return {
        "format_version": 1,
        "files": [
            ArtifactFile(
                path="decision.json",
                sha256=sha256_file(decision),
                bytes=decision.stat().st_size,
            )
        ],
        "base_model": "synthetic-" + rung,
        "method": rung,
        "adapter_format": "json",
        "predictor": "local-cpu",
        "label_field": "category",
        "labels": list(labels),
    }


@dataclass(frozen=True)
class Setup:
    """What to build. The defaults give a passing gate on synthetic rows."""

    truths: Sequence[str] = tuple(LABELS[i % 3] for i in range(120))
    payees: Sequence[str] | None = None  # one per row; default: forty payees in turn
    guesses: Mapping[str, Guess] = field(default_factory=dict[str, Guess])
    thresholds: Mapping[str, float | None] = field(default_factory=dict[str, float | None])
    provenance: Provenance = "synthetic"
    gate: Mapping[str, JsonValue] = field(default_factory=lambda: dict(DEFAULT_GATE))
    quota: int = 20
    lock: bool = True
    carved: bool = False  # record a carve, which the lock then completes (tier T1)
    trained_spec_hash: str | None = None  # default: the frozen spec hash
    serving: str | None = None  # `serving_rung` of the run config; None leaves it out
    task: str = TASK
    n_real: int = 0  # the first rows that are `real` whatever `provenance` says
    split_method: str = "time"  # of the frozen split
    cutoff: str | Mapping[str, str] = "2026-01-01"  # of the frozen split; a chain needs `CUTOFF`
    train_dates: Sequence[str | None] = ("2025-11-01",) * 20  # None leaves the date out
    dev_dates: Sequence[str | None] = ("2025-12-01",) * 5


DEFAULT_GUESSES: Final[dict[str, Guess]] = {
    "majority": right_first(40),
    "keyword_rules": right_first(60),
    "payee_lookup": right_first(70),
    "tfidf_logreg": right_first(108),
}


def write_inputs(
    directory: Path,
    splits: Mapping[str, Sequence[tuple[dict[str, JsonValue], dict[str, JsonValue]]]],
) -> str:
    """Write `<split>.parquet` of `(input, label)` rows, each with the row ID that the import gives,
    and return their `dataset_hash`."""
    directory.mkdir(parents=True, exist_ok=True)
    ids: dict[str, JsonValue] = {}
    for split, pairs in splits.items():
        rows = sorted(
            [
                make_record(row, label, split=split, group_by=(), source_row=0).row_id,
                canonical_json(row).decode("utf-8"),
                canonical_json(label).decode("utf-8"),
            ]
            for row, label in pairs
        )
        ids[split] = [row[0] for row in rows]
        with duckdb.connect() as db:
            db.execute("CREATE TABLE rows(row_id VARCHAR, input_json VARCHAR, label_json VARCHAR)")
            db.executemany("INSERT INTO rows VALUES (?, ?, ?)", rows)
            db.execute(f"COPY rows TO '{directory / f'{split}.parquet'}' (FORMAT parquet)")
    return content_id("dh", ids)


def _write_inputs(directory: Path, setup: Setup) -> str:
    """Write the train and dev files of a Classify bench and return their `dataset_hash`."""
    splits: dict[str, list[tuple[dict[str, JsonValue], dict[str, JsonValue]]]] = {}
    for split, dates in (("train", setup.train_dates), ("dev", setup.dev_dates)):
        splits[split] = [
            (
                # `account` keeps the rows of two tasks apart, and so their hashes.
                {"description": payee_name(i), "account": setup.task}
                | ({} if day is None else {"date": day}),
                {"category": LABELS[i % 3]},
            )
            for i, day in enumerate(dates)
        ]
    return write_inputs(directory, splits)


def build_bench(root: Path, setup: Setup, project: Project | None = None) -> Bench:
    """Build one run of `setup.task`, in `project` when one is given."""
    if project is not None:
        pass
    elif setup.quota == ProtectedControls().holdout_eval_quota:
        project = make_project(root)
    else:
        project = Project.init(
            root / "test",
            "test",
            protected_home=root / "protected",
            controls=ProtectedControls(holdout_eval_quota=setup.quota),
        )
    task_dir = project.paths().task_dir(setup.task)
    task_dir.mkdir(parents=True, exist_ok=True)
    document = task_document(setup.gate) | {"name": setup.task}
    (task_dir / "task.yaml").write_text(yaml.safe_dump(document), "utf-8")
    spec = load_task_file(task_dir / "task.yaml")

    payees = setup.payees or [payee_name(i % 40) for i in range(len(setup.truths))]
    rows = [
        HoldoutRow(
            row_id=f"row_{i:05d}",
            input_hash=f"in_{i:05d}",
            group_key=f"g_{i:05d}",
            input={
                "date": (date(2026, 1, 1) + timedelta(days=i)).isoformat(),
                "description": payees[i],
            },
            label={"category": truth},
            provenance="real" if i < setup.n_real else setup.provenance,
        )
        for i, truth in enumerate(setup.truths)
    ]
    frozen = FrozenControls(
        gate=spec.gate.model_dump(mode="json"),
        metric=spec.metric.model_dump(mode="json"),
        split={
            "method": setup.split_method,
            "train": 70,
            "dev": 15,
            "holdout": 15,
            "cutoff": setup.cutoff,
        },
        spec_hash=spec_hash(spec),
        scorer_hash="synthetic",
        project_id=project.config.project_id,
        task=setup.task,
        privacy_class="local_only",
        dataset_id=DATASET_ID,
    )
    if setup.lock:
        store = project.protected()
        if setup.carved:
            store.begin_carve(
                setup.task,
                source_name="synthetic.csv",
                source_sha256="0" * 64,
                ds_id=DATASET_ID,
                context={},
            )
        store.holdout_append(setup.task, rows)
        store.holdout_lock(setup.task, frozen)

    dataset_hash = _write_inputs(root / "inputs" / setup.task, setup)
    record = RunStore(project).create(
        setup.task,
        {
            "task_version": 1,
            "task_spec_hash": setup.trained_spec_hash or frozen.spec_hash,
            "dataset_ids": [DATASET_ID],
            "dataset_hash": dataset_hash,
            "backend": "local-cpu",
            "recipe_id": "recipe_synthetic",
            **({} if setup.serving is None else {"serving_rung": setup.serving}),
        },
        None,
    )
    bench = Bench(
        project, record.run_id, record.run_dir, rows, task=setup.task, dataset_hash=dataset_hash
    )
    for rung in RUNGS:
        guess = setup.guesses.get(rung, DEFAULT_GUESSES[rung])
        manifest = write_artifact(
            record.run_dir / "artifacts" / rung,
            rung,
            setup.thresholds.get(rung, 0.5),
            LABELS,
            ENVIRONMENT,
            dataset_hash=dataset_hash,
        )
        bench.predictors[rung] = Stub(
            manifest,
            {
                canonical_json(row.input): guess(i, str(row.label["category"]))
                for i, row in enumerate(rows)
            },
        )
    _write_inputs(record.run_dir / "inputs", setup)
    return bench


@pytest.fixture
def make_bench(tmp_path: Path) -> Callable[..., Bench]:
    """Build one bench. Keyword arguments are the fields of `Setup`."""

    def build(**changes: object) -> Bench:
        root = tmp_path / f"b{len(list(tmp_path.glob('b*')))}"
        root.mkdir()
        return build_bench(root, Setup(**changes))  # pyright: ignore[reportArgumentType] - the tests pass Setup fields

    return build
