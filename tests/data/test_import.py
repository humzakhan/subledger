"""REQ-006-01 to 006-04 and 006-08. All data is synthetic."""

import json
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import date
from pathlib import Path
from typing import ClassVar

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from pydantic import BaseModel, ValidationError

from subledger.checks import registry
from subledger.checks.base import CheckContext, CheckResult, NoParams, Target, passed
from subledger.core.errors import ErrorCode, OpFailure, SubledgerError
from subledger.core.ids import content_id
from subledger.core.operation import OpResult
from subledger.data import (
    CarveRequest,
    ImportMapping,
    ImportRequest,
    ImportResult,
    MoneySource,
    carve,
    select_rows,
)
from subledger.data.csv_bytes import CsvError, read_csv_bytes
from subledger.data.importer import SourceTable, read_source, validate_rows
from subledger.data.later_import import import_rows
from subledger.data.lock import project_lock
from subledger.storage import Project
from subledger.taskspec.loader import load_task_file
from subledger.taskspec.models import TaskSpec
from subledger.testing.project import (
    make_project,
    synthetic_rows,
    write_csv,
    write_task,
)
from tests.data.conftest import TASK, Carved, dated

_OLD = date(2025, 1, 1)  # before every cutoff of the carve
_COUNT_KEYS = ("source_rows", "accepted", "train", "dev", "holdout", "excluded", "quarantined")
_MANIFEST_KEYS = (
    "ds_id",
    "task",
    "task_version",
    "task_spec_hash",
    "provenance",
    "source_file_name",
    "source_file_sha256",
    "rows_sha256",
    "partition_hashes",
    "mapping",
    "split",
    "counts",
    "quarantine_by_reason",
    "created_at",
)


class _Passes:
    name: ClassVar[str] = "schema_valid"
    targets: ClassVar[frozenset[Target]] = frozenset(Target)
    ParamsModel: ClassVar[type[BaseModel]] = NoParams

    @classmethod
    def covers(cls, params: BaseModel, task: TaskSpec) -> frozenset[str]:
        return frozenset()

    @classmethod
    def required_tables(cls, params: BaseModel) -> frozenset[str]:
        return frozenset()

    def run(self, ctx: CheckContext) -> CheckResult:
        return passed(self.name, ctx)


def _carve(
    project: Project, path: Path, mapping: ImportMapping | None = None
) -> OpResult[ImportResult]:
    request = CarveRequest(
        task="classify-expense", file=path, provenance="synthetic", mapping=mapping
    )
    return carve(project, request, scorer_hash="sc_stub")


def _result(outcome: OpResult[ImportResult]) -> ImportResult:
    assert outcome.data is not None
    return outcome.data


def _fails(project: Project, path: Path, mapping: ImportMapping | None = None) -> SubledgerError:
    with pytest.raises(SubledgerError) as caught:
        _carve(project, path, mapping)
    return caught.value


def _project(tmp_path: Path, name: str = "p") -> Project:
    project = make_project(tmp_path, name=name)
    write_task(project)
    return project


def test_req_006_01_formats(tmp_path: Path) -> None:
    """REQ-006-01: carve MUST accept CSV with a header (BOM allowed) and Parquet, and fail with
    E_VALIDATION for any other format or a CSV with no header."""
    rows = synthetic_rows(40)
    bom = write_csv(tmp_path / "bom [1].csv", rows)
    bom.write_bytes(b"\xef\xbb\xbf" + bom.read_bytes())
    # Read as a glob pattern, "bom [1].csv" names this other file.
    write_csv(tmp_path / "bom 1.csv", synthetic_rows(30))
    assert _result(_carve(_project(tmp_path, "a"), bom)).n_accepted == 40

    parquet = tmp_path / "rows.parquet"
    pq.write_table(pa.Table.from_pylist(rows), parquet)
    assert _result(_carve(_project(tmp_path, "b"), parquet)).n_accepted == 40

    project = _project(tmp_path, "c")
    other = tmp_path / "rows.tsv"
    other.write_text("date\n", encoding="utf-8")
    empty = tmp_path / "empty.csv"
    empty.write_bytes(b"")
    headless = tmp_path / "headless.csv"
    headless.write_text("2026-01-01,alder,1.00,USD,meals\n", encoding="utf-8")
    for path in (other, empty, headless):
        assert _fails(project, path).code is ErrorCode.E_VALIDATION
        assert path.is_file()


def test_req_006_33_json_lines(tmp_path: Path) -> None:
    """REQ-006-33: JSON Lines imports as the same rows as CSV; a broken line, a float amount and
    a nested value are refused without printing a value."""
    rows = synthetic_rows(40)

    def jsonl(name: str, items: list[dict[str, object]], *, head: str = "") -> Path:
        path = tmp_path / f"{name}.jsonl"
        lines = [head, *(json.dumps(item) for item in items)]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
        return path

    same = _result(_carve(_project(tmp_path, "csv"), write_csv(tmp_path / "rows.csv", rows)))
    objects = [dict[str, object](row) for row in rows]
    objects[0]["note"] = {"only": "here"}  # not mapped, and missing from every other line
    read = _result(_carve(_project(tmp_path, "jsonl"), jsonl("rows", objects)))
    assert (read.ds_id, read.n_accepted) == (same.ds_id, 40)

    nested = [*objects, {**objects[1], "description": ["alder"]}]
    outcome = _result(_carve(_project(tmp_path, "nested"), jsonl("nested", nested)))
    assert (outcome.n_accepted, outcome.quarantine_by_reason) == (40, {"schema_invalid": 1})

    project = _project(tmp_path, "bad")
    floats = jsonl("float", [{**objects[0], "amount": 1.5}])
    assert _fails(project, floats).code is ErrorCode.E_MONEY_FLOAT
    for line in ("[1]", '{"date": 1, "date": 2}', '{"amount": NaN}', '{"SECRET', "7"):
        error = _fails(project, jsonl("broken", objects, head=line))
        assert error.code is ErrorCode.E_VALIDATION
        assert "Line 1 " in error.message
        assert "SECRET" not in error.message
    assert _fails(project, jsonl("empty", [])).code is ErrorCode.E_VALIDATION


def test_req_006_02_default_mapping_and_missing_columns(tmp_path: Path) -> None:
    """REQ-006-02: same-name columns by default; every missing column is named and nothing is
    written; a column mapped to input and label is mapping_target_leak."""
    project = _project(tmp_path)
    broken = write_csv(tmp_path / "broken.csv", [{"date": "2026-01-01", "description": "alder"}])

    missing = _fails(project, broken)

    assert missing.code is ErrorCode.E_VALIDATION
    assert all(name in missing.message for name in ("amount", "currency", "category"))
    assert "alder" not in missing.message
    assert list((project.root / "data").iterdir()) == []
    assert project.protected().carve_record("classify-expense") is None

    source = write_csv(tmp_path / "rows.csv", synthetic_rows(40))
    leak = ImportMapping(
        inputs={
            "date": "date",
            "description": "category",
            "amount": MoneySource(amount_column="amount", currency_column="currency"),
        },
        labels={"category": "category"},
    )
    assert "mapping_target_leak" in _fails(project, source, leak).message

    assert _result(_carve(project, source)).n_accepted == 40


def test_req_006_03_schema_invalid_quarantined(tmp_path: Path) -> None:
    """REQ-006-03: a row that fails a schema is quarantined as schema_invalid, and the
    quarantine file and messages hold only counts, column names and reason codes."""
    project = _project(tmp_path)
    rows = synthetic_rows(40)
    rows[0]["category"] = "SENTINEL-LABEL"
    rows[1]["date"] = "SENTINEL-DATE"
    rows[2]["description"] = ""

    outcome = _carve(project, write_csv(tmp_path / "rows.csv", rows))

    result = _result(outcome)
    assert result.n_quarantined == 3
    assert result.quarantine_by_reason == {"schema_invalid": 3}
    assert result.n_accepted == 37
    path = project.paths().dataset_dir("classify-expense", result.ds_id) / "quarantine.parquet"
    table = pq.read_table(path).to_pydict()
    assert table == {
        "source_row": [1, 2, 3],
        "reason_code": ["schema_invalid"] * 3,
        "field": ["category", "date", "description"],
    }
    assert "SENTINEL" not in json.dumps([w.model_dump() for w in outcome.warnings])


def test_req_006_04_money_parse_and_float_parquet(tmp_path: Path) -> None:
    """REQ-006-04: Money is parsed by parse_amount, a bad amount is amount_unparsable, and a
    float Parquet money column is E_MONEY_FLOAT."""
    rows = synthetic_rows(40)
    rows[0]["amount"] = "1.234"
    rows[1]["amount"] = "SENTINEL"
    rows[2]["amount"] = "(1,234.50)"
    rows[3]["amount"] = ""
    project = _project(tmp_path, "a")

    result = _result(_carve(project, write_csv(tmp_path / "rows.csv", rows)))

    assert result.quarantine_by_reason == {"amount_unparsable": 3}
    path = project.paths().dataset_dir("classify-expense", result.ds_id) / "rows.parquet"
    inputs = [json.loads(text) for text in pq.read_table(path).column("input_json").to_pylist()]
    assert {"amount_minor": -123450, "currency": "USD"} in [item["amount"] for item in inputs]

    floats = tmp_path / "floats.parquet"
    pq.write_table(
        pa.Table.from_pylist([{**row, "amount": 1.5} for row in synthetic_rows(40)]), floats
    )
    other = _project(tmp_path, "b")
    assert _fails(other, floats).code is ErrorCode.E_MONEY_FLOAT
    assert floats.is_file()

    table = pa.Table.from_pylist(synthetic_rows(40))
    encoded = tmp_path / "dictionary.parquet"
    pq.write_table(
        table.set_column(
            table.column_names.index("amount"), "amount", pa.array([1.5] * 40).dictionary_encode()
        ),
        encoded,
    )
    assert _fails(other, encoded).code is ErrorCode.E_MONEY_FLOAT

    # A float cell under a column type that does not say float.
    spec = load_task_file(other.paths().task_dir("classify-expense") / "task.yaml")
    row: dict[str, object] = {**synthetic_rows(1)[0], "amount": 1.5}
    with pytest.raises(SubledgerError) as hidden:
        validate_rows(spec, SourceTable(list(row), frozenset(), [row]), None)
    assert hidden.value.code is ErrorCode.E_MONEY_FLOAT


def test_req_006_08_provenance_required_and_recorded(tmp_path: Path) -> None:
    """REQ-006-08: provenance is required, recorded in the manifest and on every holdout row."""
    with pytest.raises(ValidationError):
        CarveRequest.model_validate({"task": "classify-expense", "file": "rows.csv"})
    project = _project(tmp_path)

    result = _result(_carve(project, write_csv(tmp_path / "rows.csv", synthetic_rows(40))))

    directory = project.paths().dataset_dir("classify-expense", result.ds_id)
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["provenance"] == "synthetic"
    held = project.protected().holdout_read("classify-expense")
    assert len(held) == result.n_holdout
    assert {row.provenance for row in held} == {"synthetic"}


def _old(carved: Carved, rows: list[dict[str, str]], **extra: object) -> OpResult[ImportResult]:
    """Import a second file whose dates all fall before the holdout cutoff."""
    request = ImportRequest.model_validate(
        {"task": TASK, "file": carved.csv(rows, "history.csv"), "provenance": "synthetic", **extra}
    )
    return import_rows(carved.project, request, environ={})


def _files(root: Path) -> dict[str, tuple[int, bytes]]:
    return {
        path.relative_to(root).as_posix(): (path.stat().st_mtime_ns, path.read_bytes())
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def test_req_006_05_label_checks_and_strict(
    carved: Carved, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-006-05: `data.import` MUST run the task's `label` checks and quarantine a failing row
    under the code of the first failing check, and with `strict` set it MUST return
    `E_CHECK_FAILED` when any row is quarantined, and in every case it MUST emit a
    `quarantined_rows` warning with the count when any row is quarantined."""
    rows = [dated(_OLD, 0), dated(_OLD, 1, label="rent")]
    outcome = _old(carved, rows)
    assert outcome.data is not None
    assert outcome.data.quarantine_by_reason == {"schema_invalid": 1}
    assert [(w.code, w.message) for w in outcome.warnings] == [
        ("quarantined_rows", "1 rows were quarantined.")
    ]
    # With a schema check that passes, the next check in the order is the first that fails.
    monkeypatch.setitem(registry.CHECKS, "schema_valid", _Passes)
    again = _old(carved, [dated(_OLD, 2), dated(_OLD, 3, label="rent")])
    assert again.data is not None
    assert again.data.quarantine_by_reason == {"label_not_in_set": 1}

    before = _files(carved.project.root / "data")
    with pytest.raises(OpFailure) as failed:
        _old(carved, [dated(_OLD, 4), dated(_OLD, 5, label="rent")], strict=True)
    assert [item.code for item in failed.value.errors] == ["E_CHECK_FAILED"]
    assert [item.code for item in failed.value.warnings] == ["quarantined_rows"]
    assert _files(carved.project.root / "data") == before


def test_req_006_06_duplicates_and_conflicts(carved: Carved) -> None:
    """REQ-006-06: `data.import` MUST drop exact duplicate rows within a file, counting them in
    `n_duplicates_dropped`, and MUST quarantine every row of an input that has two different
    labels as `label_conflict`."""
    twice = dated(_OLD, 0)
    conflict = dated(_OLD, 1)
    rows = [twice, twice, conflict, {**conflict, "category": "travel"}, conflict, dated(_OLD, 2)]
    data = _old(carved, rows).data
    assert data is not None
    assert (data.n_source_rows, data.n_accepted, data.n_duplicates_dropped) == (6, 2, 1)
    assert data.quarantine_by_reason == {"label_conflict": 3}


def test_req_006_07_reimport_is_noop(carved: Carved) -> None:
    """REQ-006-07: `ds_id` MUST be computed as in section 1.3, and a second `data.import` of the
    same file MUST return the same `ds_id` with `already_imported` true, an `already_imported`
    warning, and no file under `data/` rewritten."""
    rows = [dated(_OLD, 0), dated(_OLD, 1, label="travel")]
    first = _old(carved, rows).data
    assert first is not None
    assert not first.already_imported
    visible = pq.read_table(
        carved.project.paths().dataset_dir(TASK, first.ds_id) / "rows.parquet"
    ).column("row_id")
    assert first.ds_id == content_id(
        "ds", {"task": TASK, "provenance": "synthetic", "rows": sorted(visible.to_pylist())}
    )
    before = _files(carved.project.root / "data")
    second = _old(carved, rows)
    assert second.data is not None
    assert (second.data.ds_id, second.data.already_imported) == (first.ds_id, True)
    assert [w.code for w in second.warnings] == ["already_imported"]
    assert _files(carved.project.root / "data") == before


def test_req_006_09_manifest_and_quarantine_columns(carved: Carved) -> None:
    """REQ-006-09: The manifest MUST contain exactly the keys shown in section 1.5, and the
    quarantine file MUST contain only the columns `source_row`, `reason_code`, `field`."""
    data = _old(carved, [dated(_OLD, 0), dated(_OLD, 1, label="rent")]).data
    assert data is not None
    for ds_id in (carved.ds_id, data.ds_id):
        folder = carved.project.paths().dataset_dir(TASK, ds_id)
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        assert sorted(manifest) == sorted(_MANIFEST_KEYS)
        assert sorted(manifest["counts"]) == sorted(_COUNT_KEYS)
        columns = pq.read_table(folder / "quarantine.parquet").column_names
        assert columns == ["source_row", "reason_code", "field"]


def test_req_006_22_concurrent_imports_one_dataset(carved: Carved) -> None:
    """REQ-006-22: `data.import` MUST take the project lock for its whole run, so two concurrent
    imports of the same file produce one dataset and no corrupt files."""
    rows = [dated(_OLD, number) for number in range(20)]
    carved.csv(rows, "history.csv")
    request = ImportRequest(task=TASK, file=carved.root / "history.csv", provenance="synthetic")
    lock = carved.project.root / ".subledger" / "lock"
    lock.write_bytes(b"x")  # every holder locks the first byte, however long the file is
    again = CarveRequest(task=TASK, file=request.file, provenance="synthetic")
    with ThreadPoolExecutor(max_workers=3) as pool:
        with project_lock(carved.project):
            with lock.open("ab") as handle:
                handle.write(b"y")
            waiting = [
                pool.submit(import_rows, carved.project, request, environ={}) for _ in range(2)
            ]
            carving = pool.submit(carve, carved.project, again, scorer_hash="sc_stub", environ={})
            done, _ = wait([*waiting, carving], timeout=1.0)
            assert not done  # none runs while another holder has the project
        refused = carving.exception(timeout=60)
        assert isinstance(refused, SubledgerError)
        assert refused.code is ErrorCode.E_HOLDOUT_LOCKED
        results = [future.result(timeout=60).data for future in waiting]
    first, second = (result for result in results if result is not None)
    assert first.ds_id == second.ds_id
    assert sorted([first.already_imported, second.already_imported]) == [False, True]
    folders = sorted(p.name for p in (carved.project.root / "data" / TASK).iterdir())
    assert folders == sorted([carved.ds_id, first.ds_id])
    selection = select_rows(carved.project, TASK, [first.ds_id])
    assert len(selection.train_ids) + len(selection.dev_ids) == 20


def test_req_006_28_csv_reading_rule(tmp_path: Path) -> None:
    """REQ-006-28: `data.import` MUST read a CSV file as RFC 4180 with every field a string: the
    header is the first non-blank line, spaces and quotes outside a quoted field are data, `"x"y`
    reads as one field, and a row with another field count than the header fails the file."""
    project = _project(tmp_path)
    good = write_csv(tmp_path / "good.csv", synthetic_rows(40))
    header, *lines = good.read_text(encoding="utf-8").splitlines()

    titled = tmp_path / "titled.csv"
    titled.write_text("\n".join(["Fictional statement", header, *lines]), encoding="utf-8")
    assert _fails(project, titled).code is ErrorCode.E_VALIDATION

    quoted = tmp_path / "quoted.csv"
    quoted.write_text('a,b\n1, "x"\n2,"x"y\n', encoding="utf-8")
    assert [row["b"] for row in read_source(quoted).rows] == [' "x"', "xy"]

    trailing = tmp_path / "trailing.csv"  # the comma starts on data row 3
    ragged = [*lines[:2], *(f"{line}," for line in lines[2:])]
    trailing.write_text("\n".join([header, *ragged]), encoding="utf-8")
    refused = _fails(project, trailing)
    assert refused.code is ErrorCode.E_VALIDATION
    assert refused.message == (  # the whole message, so it holds no row text
        "A row has a different number of fields than the header: "
        "data row 3 has 6, the header has 5."
    )

    with pytest.raises(CsvError) as undecodable:
        read_csv_bytes(b"a,b\n\xff,2\n")
    assert undecodable.value.__cause__ is None  # the decode error holds the whole source
    assert undecodable.value.__suppress_context__
    assert undecodable.value.__context__ is None
