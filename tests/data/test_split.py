"""REQ-006-10 and 006-24. All data is synthetic."""

import json
from datetime import date, timedelta
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.data import (
    CarveRequest,
    ImportRequest,
    bucket,
    carve,
    partition,
    time_cutoffs,
)
from subledger.data.later_import import import_rows
from subledger.scoring.chain_checks import earliest_day
from subledger.storage import Project
from subledger.taskspec.loader import load_task_file
from subledger.taskspec.models import SplitSpec
from subledger.testing.leakscan import scan
from subledger.testing.project import (
    make_project,
    synthetic_rows,
    write_csv,
    write_task,
)
from tests.data.conftest import TIME, Carved, dated

GROUP = "{method: group, train: 50, dev: 25, holdout: 25, group_by: [description]}"
_SALT = "0123456789abcdef" * 2
RANDOM = "{method: random, train: 50, dev: 25, holdout: 25, allow_random: true}"


def _pin_salt(project: Project) -> None:
    """A group or random split depends on the salt. A fixed one makes the carve repeatable."""
    con = project.protected().connect()
    with con:
        (generated,) = con.execute("SELECT value FROM meta WHERE key = 'salt'").fetchone()
        assert len(generated) == 32
        con.execute("UPDATE meta SET value = ? WHERE key = 'salt'", (_SALT,))
    con.close()


def _kind(project: Project) -> object:
    frozen = project.protected().holdout_state("classify-expense").frozen
    assert frozen is not None
    return frozen.split["evaluation_kind"]


def _carve(tmp_path: Path, name: str, rows: list[dict[str, str]], split: str | None = None):
    project = make_project(tmp_path, name=name)
    _pin_salt(project)
    if split is None:
        write_task(project)
    else:
        write_task(project, split=split)
    source = write_csv(tmp_path / f"{name}.csv", rows)
    request = CarveRequest(task="classify-expense", file=source, provenance="synthetic")
    return project, carve(project, request, scorer_hash="sc_stub")


def _visible(project: Project) -> list[dict[str, object]]:
    path = next((project.root / "data" / "classify-expense").glob("ds_*/rows.parquet"))
    return pq.read_table(path).to_pylist()


def test_req_006_10_bucket_vector_and_total_partition(tmp_path: Path) -> None:
    """REQ-006-10: the bucket vector, every bucket in exactly one partition, and a salt that is
    in no file under the project directory."""
    assert bucket("1337", "row1") == 47
    default = SplitSpec(train=70, dev=15, holdout=15)
    assert partition(47, default) == "train"
    for split in (default, SplitSpec(train=1, dev=1, holdout=98)):
        parts = [partition(b, split) for b in range(100)]
        assert [parts.count(name) for name in ("train", "dev", "holdout")] == [
            split.train,
            split.dev,
            split.holdout,
        ]

    rows = synthetic_rows(26) * 3
    for number, row in enumerate(rows):
        rows[number] = {**row, "amount": f"{number}.00"}
    project, _ = _carve(tmp_path, "p", rows, GROUP)
    assert project.protected().bucket("row1") == bucket(_SALT, "row1")
    assert scan(project.root, [_SALT]) == []


def test_req_006_24_time_default_group_and_random_flag(tmp_path: Path) -> None:
    """REQ-006-24: time is the default with equal dates on one side, group keeps a group
    together, random needs allow_random and warns; date ties, a tiny file, a dominant vendor."""
    split = SplitSpec(train=70, dev=15, holdout=15)
    assert split.method == "time"
    days = [(date(2026, 1, 1) + timedelta(days=i)).isoformat() for i in range(100)]
    # SPEC-006 section 1.4 gives the formula and no vectors; these follow it by hand.
    assert time_cutoffs(days, split) == (days[85], days[70])
    assert time_cutoffs(days[:40], split) == (days[34], days[28])
    assert time_cutoffs(days[:3], split) == (days[2], days[1])
    assert time_cutoffs(["2026-03-01"] * 10, split) == ("2026-03-01", "2026-03-01")
    with pytest.raises(SubledgerError) as short:
        time_cutoffs(days[:1], split)
    assert short.value.code is ErrorCode.E_HOLDOUT_TOO_SMALL

    # Date ties: rows 30 to 39 share one date, so all of them land in the holdout.
    rows = synthetic_rows(40)
    for row in rows[30:]:
        row["date"] = "2026-03-01"
    project, outcome = _carve(tmp_path, "ties", rows)
    assert _kind(project) == "future_transactions"
    assert outcome.data is not None
    assert (outcome.data.n_holdout, outcome.data.n_dev, outcome.data.n_train) == (10, 2, 28)
    assert outcome.warnings == []

    one_date = [{**row, "date": "2026-03-01"} for row in synthetic_rows(40)]
    dominant = [{**row, "description": "alder shop"} for row in synthetic_rows(40)]
    for name, bad, code in (
        ("tiny", synthetic_rows(2), "partition_empty"),
        ("oneday", one_date, "partition_empty"),
        ("dominant", dominant, "units_too_few"),
    ):
        with pytest.raises(SubledgerError) as caught:
            _carve(tmp_path, name, bad)
        assert caught.value.code is ErrorCode.E_HOLDOUT_TOO_SMALL
        assert code in caught.value.message

    grouped = [{**row, "amount": f"{n}.00"} for n, row in enumerate(synthetic_rows(26) * 3)]
    project, _ = _carve(tmp_path, "group", grouped, GROUP)
    sides: dict[object, set[object]] = {}
    for row in _visible(project):
        sides.setdefault(row["group_key"], set()).add(row["split"])
    for held in project.protected().holdout_read("classify-expense"):
        sides.setdefault(held.group_key, set()).add("holdout")
    assert all(len(found) == 1 for found in sides.values())
    assert _kind(project) == "unseen_groups"

    project, randomised = _carve(tmp_path, "random", grouped, RANDOM)
    assert _kind(project) == "random_rows"
    assert [warning.code for warning in randomised.warnings] == ["random_split"]
    for name, refused in (
        ("noflag", "{method: random, train: 50, dev: 25, holdout: 25}"),
        (
            "mixed",
            "{method: time, train: 70, dev: 15, holdout: 15, time_field: date, "
            "group_by: [description]}",
        ),
    ):
        with pytest.raises(SubledgerError) as caught:
            _carve(tmp_path, name, synthetic_rows(40), refused)
        assert caught.value.code is ErrorCode.E_TASK_SPEC_INVALID


def _splits(project: Project, ds_id: str) -> dict[str, str]:
    path = project.paths().dataset_dir("classify-expense", ds_id) / "rows.parquet"
    return {row["row_id"]: row["split"] for row in pq.read_table(path).to_pylist()}


@pytest.mark.parametrize("split", [TIME, GROUP])
def test_req_006_12_stable_across_imports(tmp_path: Path, split: str) -> None:
    """REQ-006-12: Importing a second file MUST NOT change the partition of any row that was in
    the first file."""
    carved = Carved(tmp_path, split=split)
    first = _splits(carved.project, carved.ds_id)
    newer = [*carved.rows, *[dated(date(2025, 1, 1), number) for number in range(10)]]
    request = ImportRequest(
        task="classify-expense", file=carved.csv(newer, "more.csv"), provenance="synthetic"
    )
    outcome = import_rows(carved.project, request, environ={})
    assert outcome.data is not None
    second = _splits(carved.project, outcome.data.ds_id)
    assert {row_id: second.get(row_id) for row_id in first} == first
    assert _splits(carved.project, carved.ds_id) == first


def test_req_006_34_split_by_date(tmp_path: Path) -> None:
    """REQ-006-34: the task's dates are the cuts, they are frozen, the usable-partition rules
    still apply and a later import uses them."""
    shops = ("alder", "birch", "cedar", "dune", "elm")
    rows = [
        dated(date(2026, 1, 1), n, label=("meals", "travel")[n % 2], payee=f"{shops[n % 5]} shop")
        for n in range(60)
    ]
    split = "{method: time, dev_from: '2026-02-01', holdout_from: '2026-02-10', time_field: date}"
    carved = Carved(tmp_path / "p", split=split, rows=rows)
    frozen = carved.project.protected().holdout_state("classify-expense").frozen
    assert frozen is not None
    assert frozen.split["cutoff"] == {"dev_cut": "2026-02-01", "holdout_cut": "2026-02-10"}
    assert (
        "first_record" not in frozen.split
    )  # a Classify row has one date: the cutoff (REQ-007-53)
    spec = load_task_file(carved.project.paths().task_dir("classify-expense") / "task.yaml")
    assert earliest_day(spec, frozen) == date(2026, 2, 10)
    visible = {
        json.loads(str(row["input_json"]))["date"]: row["split"] for row in _visible(carved.project)
    }
    assert len(visible) == 40  # 31 days of January, then 9 of February
    assert {day for day, side in visible.items() if side == "dev"} == {
        f"2026-02-0{day}" for day in range(1, 10)
    }

    later = [dated(date(2026, 1, 31), n, payee=f"later {n}") for n in range(20)]
    outcome = import_rows(
        carved.project,
        ImportRequest(
            task="classify-expense",
            file=carved.csv(later, "later.csv"),
            provenance="synthetic",
        ),
    )
    assert outcome.data is not None
    assert (outcome.data.n_train, outcome.data.n_dev) == (1, 9)

    with pytest.raises(SubledgerError) as caught:
        _carve(tmp_path, "early", rows, split.replace("2026-02-10", "2027-01-01"))
    assert caught.value.code is ErrorCode.E_HOLDOUT_TOO_SMALL
