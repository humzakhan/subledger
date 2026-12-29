"""A locked Match holdout and a run with small fake Match artifacts, for the scorer tests.

SYNTHETIC: every case, record, amount and artifact is made up. No client data.

Each case has four records: `a` (money out) and `b` (the same money in) are one true link. `c`
(money in) and `d` (money out) have another amount and no link: equal `unit_fields` alone make them
one unit. So 60 cases hold 240 records, 120 units and 60 units with a true link. The linked amounts
repeat every 30 cases.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Final

import yaml
from pydantic import JsonValue

from subledger.core.ids import canonical_json
from subledger.core.operation import OpResult
from subledger.scoring.evaluator import eval_run
from subledger.scoring.models import Report
from subledger.storage.project import Project
from subledger.storage.records import FrozenControls, HoldoutRow
from subledger.storage.runs import RunStore
from subledger.taskspec.loader import load_task_file, spec_hash
from subledger.testing.project import make_project
from tests.scoring.conftest import write_artifact, write_inputs

TASK: Final = "match-transfers"
CASES: Final = 60
SERVING: Final = "pair_logreg"
EXAMPLE: Final = Path(__file__).parents[2] / "tasks" / "examples" / TASK / "task.yaml"


def record_id(case: int, letter: str) -> str:
    return f"rec_{case:03d}{letter}"


def case_row(i: int) -> HoldoutRow:
    day = (date(2026, 1, 1) + timedelta(days=i)).isoformat()
    amounts = {"a": -(1000 + i % 30), "b": 1000 + i % 30, "c": 5000 + i, "d": -5000 - i}
    records: list[JsonValue] = [
        {
            "record_id": record_id(i, letter),
            "date": day,
            "account": "synthetic " + letter,
            "description": "synthetic transfer",
            "amount": {"amount_minor": amount, "currency": "GBP"},
        }
        for letter, amount in amounts.items()
    ]
    return HoldoutRow(
        row_id=f"row_{i:05d}",
        input_hash=f"in_{i:05d}",
        group_key=f"g_{i:05d}",
        input={"case_id": f"case_{i:05d}", "records": records},
        label={"links": [[record_id(i, "a"), record_id(i, "b")]]},
        provenance="synthetic",
    )


def outputs_for(
    rows: Sequence[HoldoutRow], n_right: int, *, abstains: bool = False
) -> list[dict[str, JsonValue]]:
    """The true link, confidence 0.9, for the first `n_right` cases.

    For the others: no link, or with `abstains` the link at confidence 0.3, which the rule's
    threshold of 0.5 sends to review.
    """
    found: list[dict[str, JsonValue]] = []
    for i, _ in enumerate(rows):
        a, b, c = (record_id(i, letter) for letter in "abc")
        right = i < n_right
        named = right or abstains
        found.append(
            {
                "links": [[a, b]] if named else [],
                "confidences": [0.9 if right else 0.3] if named else [],
                "candidates": [[a, b], [b, c]],
            }
        )
    return found


def _input_case(
    number: int, task: str, last_day: str | None
) -> tuple[dict[str, JsonValue], dict[str, JsonValue]]:
    """A train or dev case: its records are dated 2025-11-01 and the last one `last_day`."""
    row = case_row(number)
    records = row.input["records"]
    assert isinstance(records, list)
    for position, record in enumerate(records):
        assert isinstance(record, dict)
        record["account"] = task  # keeps the rows of two tasks apart
        day = "2025-11-01" if position + 1 < len(records) else last_day
        if day is None:
            del record["date"]
        else:
            record["date"] = day
    return row.input, row.label


@dataclass
class MatchStub:
    """A predictor with one fixed output for each case."""

    answers: dict[bytes, dict[str, JsonValue]]

    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]:
        return [self.answers[canonical_json(dict(case))] for case in inputs]


def set_output_kind(directory: Path, kind: str) -> None:
    path = directory / "manifest.json"
    manifest = json.loads(path.read_text("utf-8")) | {"output_kind": kind}
    path.write_bytes(canonical_json(manifest))


@dataclass
class MatchBench:
    project: Project
    run_id: str
    run_dir: Path
    rows: list[HoldoutRow]
    predictors: dict[str, MatchStub] = field(default_factory=dict[str, MatchStub])

    def evaluate(self) -> OpResult[Report]:
        return eval_run(
            self.project,
            TASK,
            self.run_id,
            clock=lambda: datetime(2026, 1, 2, tzinfo=UTC),
            load=lambda directory: self.predictors[directory.name],
        )

    def predictions(self) -> list[dict[str, JsonValue]]:
        """The per-case predictions of this run, as written to the protected store."""
        folder = self.project.protected().root / "holdout" / TASK / "predictions"
        text = (folder / f"{self.run_id}.jsonl").read_text("utf-8")
        return [json.loads(line) for line in text.splitlines()]

    def evaluations(self) -> list[str]:
        db = self.project.protected().connect()
        try:
            found = db.execute("SELECT run_id FROM holdout_evals ORDER BY seq")
            return [str(run) for (run,) in found.fetchall()]
        finally:
            db.close()


def build_match_bench(  # noqa: PLR0913 - a test builder; every option is one fault or setting
    root: Path,
    serving: str = SERVING,
    *,
    min_units: int = 20,
    early: str | None = None,
    project: Project | None = None,
    task: str = TASK,
    train_days: Sequence[str | None] = ("2025-11-01",) * 3,
    dev_days: Sequence[str | None] = ("2025-12-01",),
    stored_first: bool = True,
) -> MatchBench:
    """`early` dates one record of the first holdout case before the others of that case.

    `train_days` and `dev_days` date the last record of each train and dev case. `stored_first`
    False gives the frozen split of a carve that did not store `first_record`.
    """
    root.mkdir(parents=True, exist_ok=True)
    project = project or make_project(root)
    task_dir = project.paths().task_dir(task)
    task_dir.mkdir(parents=True, exist_ok=True)
    document = yaml.safe_load(EXAMPLE.read_text("utf-8")) | {"name": task}
    document["gate"]["min_units"] = min_units
    (task_dir / "task.yaml").write_text(yaml.safe_dump(document), "utf-8")
    spec = load_task_file(task_dir / "task.yaml")
    rows = [case_row(i) for i in range(CASES)]
    if early is not None:
        records = rows[0].input["records"]
        assert isinstance(records, list)
        assert isinstance(records[2], dict)
        records[2]["date"] = early
    split: dict[str, JsonValue] = {
        "method": "time",
        "train": 70,
        "dev": 15,
        "holdout": 15,
        "cutoff": "2026-01-01",
    }
    if stored_first:  # what the carve stores (SPEC-006 section 1.4)
        split["first_record"] = early or "2026-01-01"
    frozen = FrozenControls(
        gate=spec.gate.model_dump(mode="json"),
        metric=spec.metric.model_dump(mode="json"),
        split=split,
        spec_hash=spec_hash(spec),
        scorer_hash="synthetic",
        project_id=project.config.project_id,
        task=task,
        privacy_class="local_only",
        dataset_id="ds_synthetic0002",
    )
    store = project.protected()
    store.holdout_append(task, rows)
    store.holdout_lock(task, frozen)
    cases = {
        "train": [_input_case(100 + i, task, day) for i, day in enumerate(train_days)],
        "dev": [_input_case(200 + i, task, day) for i, day in enumerate(dev_days)],
    }
    dataset_hash = write_inputs(root / "inputs" / task, cases)
    record = RunStore(project).create(
        task,
        {
            "task_version": 1,
            "task_spec_hash": frozen.spec_hash,
            "dataset_ids": ["ds_synthetic0002"],
            "dataset_hash": dataset_hash,
            "backend": "local-cpu",
            "recipe_id": "recipe_synthetic",
            "serving_rung": serving,
        },
        None,
    )
    write_inputs(record.run_dir / "inputs", cases)
    bench = MatchBench(project, record.run_id, record.run_dir, rows)
    n_right = {"no_link": 0, "exact_rule": CASES // 2, SERVING: CASES - 3}
    for rung, right in n_right.items():
        directory = record.run_dir / "artifacts" / rung
        # The candidate's lower threshold would accept what the rule sends to review.
        threshold = 0.2 if rung == SERVING else 0.5
        write_artifact(directory, rung, threshold, [], dataset_hash=dataset_hash)
        set_output_kind(directory, "links")
        outputs = outputs_for(rows, right, abstains=rung == "exact_rule")
        if rung == "no_link":
            outputs = [{"links": [], "confidences": []} for _ in rows]
        bench.predictors[rung] = MatchStub(
            {canonical_json(row.input): out for row, out in zip(rows, outputs, strict=True)}
        )
    return bench
