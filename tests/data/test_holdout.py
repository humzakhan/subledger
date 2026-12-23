"""REQ-006-14 to 006-16. All data is synthetic."""

from datetime import date, timedelta
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import content_id
from subledger.core.operation import OpResult
from subledger.data import CarveRequest, ImportRequest, ImportResult, carve
from subledger.data.dataset import DatasetRecord
from subledger.data.importer import read_source, validate_rows
from subledger.data.later_import import import_rows
from subledger.storage.records import SplitKeys
from subledger.taskspec.loader import load_task_file
from subledger.testing.project import (
    make_project,
    synthetic_rows,
    write_csv,
    write_task,
)
from tests.data.conftest import GROUP, RANDOM, TASK, TIME, Carved, dated


def test_req_006_16_carve_rules_and_result_shape(tmp_path: Path) -> None:
    """REQ-006-16: each usable-partition rule fails with E_HOLDOUT_TOO_SMALL and changes
    nothing; the result holds totals only; a locked task is E_HOLDOUT_LOCKED."""
    project = make_project(tmp_path)
    source = tmp_path / "rows.csv"
    request = CarveRequest(task="classify-expense", file=source, provenance="synthetic")
    store = project.protected()

    one_label_train = synthetic_rows(40)
    one_label_holdout = synthetic_rows(40)
    for row in one_label_train[:28]:
        row["category"] = "meals"
    for row in one_label_holdout[34:]:
        row["category"] = "meals"
    cases = (
        ("partition_empty", synthetic_rows(2), {}),
        ("holdout_too_small", synthetic_rows(40), {"min_holdout_rows": 7}),
        ("class_support_train", one_label_train, {}),
        ("class_support_holdout", one_label_holdout, {}),
        ("units_too_few", synthetic_rows(40), {"min_units": 7}),
    )
    for code, rows, gate in cases:
        write_task(project, **gate)
        write_csv(source, rows)
        with pytest.raises(SubledgerError) as caught:
            carve(project, request, scorer_hash="sc_stub")
        assert caught.value.code is ErrorCode.E_HOLDOUT_TOO_SMALL
        assert caught.value.message.startswith(code)
        assert source.is_file()
        assert list((project.root / "data").iterdir()) == []
        assert store.carve_record("classify-expense") is None
        assert not store.holdout_state("classify-expense").locked

    write_task(project, labels=("meals", "software", "travel", "rent"))
    write_csv(source, synthetic_rows(40))
    stale = request.model_copy(update={"content": b"not the bytes of the file"})
    with pytest.raises(SubledgerError):  # the carve parses the opened bytes, not the path again
        carve(project, stale, scorer_hash="sc_stub")
    assert store.carve_record("classify-expense") is None

    write_csv(source, [*synthetic_rows(40), synthetic_rows(40)[0]])  # one exact duplicate
    outcome = carve(project, request, scorer_hash="sc_stub")

    assert outcome.data is not None
    assert outcome.data.model_dump(exclude={"ds_id"}) == {
        "already_imported": False,
        "n_source_rows": 41,
        "n_accepted": 40,
        "n_train": 28,
        "n_dev": 6,
        "n_holdout": 6,
        "n_excluded": 0,
        "n_quarantined": 0,
        "n_duplicates_dropped": 1,
        "quarantine_by_reason": {},
        "holdout_locked": True,
        "tier": "T1",
        "n_missing_labels": 1,
    }
    assert "rent" not in " ".join(warning.message for warning in outcome.warnings)
    state = store.holdout_state("classify-expense")
    assert state.locked
    assert state.carve_state == "complete"
    write_csv(source, synthetic_rows(40))
    with pytest.raises(SubledgerError) as locked:
        carve(project, request, scorer_hash="sc_stub")
    assert locked.value.code is ErrorCode.E_HOLDOUT_LOCKED


def _import(carved: Carved, rows: list[dict[str, str]]) -> OpResult[ImportResult]:
    request = ImportRequest(task=TASK, file=carved.csv(rows, "more.csv"), provenance="synthetic")
    return import_rows(carved.project, request, environ={})


@pytest.mark.parametrize("split", [TIME, GROUP, RANDOM], ids=["time", "group", "random"])
def test_req_006_14_rows_excluded_after_carve(tmp_path: Path, split: str) -> None:
    """REQ-006-14: After a carve, `data.import` MUST drop every row that the frozen split would
    send to the holdout (for `time`, a date at or after the holdout cutoff) and MUST NOT append to
    the protected holdout."""
    carved = Carved(tmp_path, split=split, rows=synthetic_rows(80))
    store = carved.project.protected()
    state = store.holdout_state(TASK)
    assert state.frozen is not None
    method, cutoff = state.frozen.split["method"], state.frozen.split["cutoff"]
    start = date(2025, 1, 1)
    if isinstance(cutoff, dict):
        start = date.fromisoformat(str(cutoff["holdout_cut"])) - timedelta(days=20)
    source = carved.csv([dated(start, number) for number in range(40)], "more.csv")
    spec = load_task_file(carved.project.paths().task_dir(TASK) / "task.yaml")

    def held_out(record: DatasetRecord) -> bool:
        if isinstance(cutoff, dict):
            return str(record.input["date"]) >= str(cutoff["holdout_cut"])
        return store.bucket(record.group_key if method == "group" else record.row_id) >= 85

    records = validate_rows(spec, read_source(source), None).records
    expected = sorted(record.row_id for record in records if not held_out(record))
    assert 0 < len(expected) < len(records)
    data = import_rows(
        carved.project,
        ImportRequest(task=TASK, file=source, provenance="synthetic"),
        environ={},
    ).data
    assert data is not None
    assert (data.n_excluded, data.n_holdout) == (len(records) - len(expected), None)
    path = carved.project.paths().dataset_dir(TASK, data.ds_id) / "rows.parquet"
    assert pq.read_table(path).column("row_id").to_pylist() == expected
    after = store.holdout_state(TASK)
    assert (after.n_rows, after.holdout_hash) == (state.n_rows, state.holdout_hash)
    with pytest.raises(SubledgerError) as refused:
        import_rows(
            carved.project,
            ImportRequest(task=TASK, file=source, provenance="synthetic"),
            environ={"SUBLEDGER_AGENT": "1"},
        )
    assert refused.value.code is ErrorCode.E_APPROVAL_REQUIRED
    if method == "time":  # a row with no time value goes to no split, so no holdout row slips in
        undated = {**dated(start, 100), "date": ""}
        old = dated(date(2020, 1, 1), 101)
        data = _import(carved, [undated, old]).data
        assert data is not None
        assert (data.n_accepted, data.n_quarantined, data.n_excluded) == (1, 1, 0)


def _observed(carved: Carved, outcome: OpResult[ImportResult]) -> object:
    """Everything an agent can see of an import: the response and the visible rows."""
    assert outcome.data is not None
    path = carved.project.paths().dataset_dir(TASK, outcome.data.ds_id) / "rows.parquet"
    return (outcome.data, outcome.warnings, pq.read_table(path).to_pylist())


def test_req_006_15_exclusion_reasons_indistinguishable(tmp_path: Path) -> None:
    """REQ-006-15: A post-lock `data.import` MUST decide exclusion by a rule whose observable
    output (counts, dataset identity, visible rows) is identical for two inputs that are
    identical except that one has a group key in the holdout, and the test MUST use neighbouring
    holdouts with the same visible history."""
    plain = Carved(tmp_path / "without", split=GROUP)
    bucketed = plain.project.protected().bucket
    state = plain.project.protected().holdout_state(TASK)
    assert state.frozen is not None
    # A payee the frozen split sends to the holdout, which the first project has never held.
    payee = next(
        name
        for name in (f"neighbour {number}" for number in range(1000))
        if bucketed(content_id("gr", [name])) >= 85
    )
    extra = dated(date(2026, 3, 1), 0, payee=payee)
    held = Carved(tmp_path / "with", split=GROUP, rows=[*plain.rows, extra])
    assert held.project.protected().holdout_state(TASK).n_rows == state.n_rows + 1
    visible = [_rows(carved, carved.ds_id) for carved in (plain, held)]
    assert visible[0] == visible[1]  # the same visible history

    again = dated(date(2025, 1, 1), 0, payee=payee)
    rows = [again, *[dated(date(2025, 1, 1), number) for number in range(1, 12)]]
    outputs = [_observed(carved, _import(carved, rows)) for carved in (plain, held)]
    assert outputs[0] == outputs[1]
    assert outputs[0] != _observed(plain, _import(plain, rows[1:]))  # the key did matter
    _assert_key_follows_the_frozen_split(tmp_path)


def _assert_key_follows_the_frozen_split(tmp_path: Path) -> None:
    """`filter_excluded` answers booleans only and picks the key itself: the caller gives every
    split key of a row, so it cannot send the key of another split method."""
    for name, split in (("time", TIME), ("group", GROUP), ("random", RANDOM)):
        store = Carved(tmp_path / name, split=split, rows=synthetic_rows(80)).project.protected()
        frozen = store.holdout_state(TASK).frozen
        assert frozen is not None
        keys = [f"key-{number}" for number in range(200)]
        held = next(key for key in keys if store.bucket(key) >= 85)
        kept = next(key for key in keys if store.bucket(key) < 85)
        cutoff = frozen.split["cutoff"]
        cut = str(cutoff["holdout_cut"]) if isinstance(cutoff, dict) else "2025-01-01"
        rows = [
            SplitKeys(row_id=kept, group_key=held, time=cut),
            SplitKeys(row_id=held, group_key=kept, time="2000-01-01"),
        ]
        expected = [False, True] if name == "random" else [True, False]
        assert store.filter_excluded(TASK, rows) == expected, name
        if name == "time":
            with pytest.raises(SubledgerError) as undated:
                store.filter_excluded(TASK, [SplitKeys(row_id=kept, group_key=kept, time=None)])
            assert undated.value.code is ErrorCode.E_VALIDATION


def _rows(carved: Carved, ds_id: str) -> object:
    path = carved.project.paths().dataset_dir(TASK, ds_id) / "rows.parquet"
    return pq.read_table(path).to_pylist()
