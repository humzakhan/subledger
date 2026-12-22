"""REQ-006-01 to 006-04 and 006-08. All data is synthetic."""

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
from pydantic import ValidationError

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.operation import OpResult
from subledger.data import CarveRequest, ImportMapping, ImportResult, MoneySource, carve
from subledger.data.importer import SourceTable, validate_rows
from subledger.storage import Project
from subledger.taskspec.loader import load_task_file
from subledger.testing.project import (
    make_project,
    synthetic_rows,
    write_csv,
    write_task,
)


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
