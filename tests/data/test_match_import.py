"""REQ-006-29 to 006-32. All data is synthetic."""

import json
import random
import shutil
from collections.abc import Sequence
from datetime import date, timedelta
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.data import CarveRequest, ImportMapping, ImportRequest, carve
from subledger.data.cases import validate_source
from subledger.data.corrections import correct
from subledger.data.importer import read_source
from subledger.data.later_import import import_rows
from subledger.data.profile import profile_dataset, profile_source
from subledger.scoring.chain_checks import earliest_day
from subledger.storage import Project
from subledger.storage.parquet import read_parquet
from subledger.taskspec.loader import load_task_file, spec_hash
from subledger.testing.project import make_project, synthetic_rows, write_csv, write_task
from tools.synth_match import generate_records, render_csv

TASK = "match-transfers"
EXAMPLE = Path(__file__).parents[2] / "tasks" / "examples" / TASK / "task.yaml"
_SALT = "0123456789abcdef" * 2
_GATE = ("min_holdout_rows: 100", "min_units: 20")


def _project(root: Path, *, min_rows: int = 2, min_units: int = 1) -> Project:
    """A project with the example task, its two holdout minimums changed, and a fixed salt."""
    root.mkdir(exist_ok=True)
    project = make_project(root)
    con = project.protected().connect()
    with con:
        con.execute("UPDATE meta SET value = ? WHERE key = 'salt'", (_SALT,))
    con.close()
    text = EXAMPLE.read_text(encoding="utf-8")
    for old, new in zip(
        _GATE, (f"min_holdout_rows: {min_rows}", f"min_units: {min_units}"), strict=True
    ):
        assert text.count(old) == 1
        text = text.replace(old, new)
    path = project.paths().task_dir(TASK) / "task.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return project


def _line(case: str, record: str, link: str, day: str, amount: str = "10.00") -> dict[str, str]:
    return {
        "case_id": case,
        "record_id": record,
        "link_id": link,
        "date": day,
        "account": "quillmoor operating",
        "description": "fictional",
        "amount": amount,
        "currency": "USD",
    }


def _pair(case: str, first: str, second: str, amount: str = "10.00") -> list[dict[str, str]]:
    """A case of one transfer: two linked records dated `first` and `second`."""
    return [
        _line(case, f"{case}-a", f"L-{case}", first, f"-{amount}"),
        _line(case, f"{case}-b", f"L-{case}", second, amount),
    ]


def _history(count: int = 10) -> list[dict[str, str]]:
    """`count` one-transfer cases, one day apart, from 2026-01-01."""
    lines: list[dict[str, str]] = []
    for number in range(count):
        day = (date(2026, 1, 1) + timedelta(days=number)).isoformat()
        lines += _pair(f"c{number + 1:02d}", day, day)
    return lines


def _carve(project: Project, lines: Sequence[dict[str, str]]):
    source = write_csv(project.root.parent / "cases.csv", list(lines))
    request = CarveRequest(task=TASK, file=source, provenance="synthetic")
    outcome = carve(project, request, scorer_hash="sc_stub", environ={})
    assert outcome.data is not None
    return outcome


def _visible(project: Project, ds_id: str) -> dict[str, str]:
    """The split of each visible case."""
    content = (project.paths().dataset_dir(TASK, ds_id) / "rows.parquet").read_bytes()
    rows = read_parquet(content, ["split", "input_json"]).rows
    return {json.loads(str(row["input_json"]))["case_id"]: str(row["split"]) for row in rows}


def test_req_006_29_rows_are_cases(tmp_path: Path) -> None:
    """The import MUST build one row per case as in section 1.3a, and the row IDs MUST NOT depend
    on the order of the source rows."""
    project = _project(tmp_path)
    spec = load_task_file(project.paths().task_dir(TASK) / "task.yaml")
    lines = [
        _line("k1", "r3", "none", "2026-01-03", "4.00"),
        _line("k2", "s1", "none", "2026-01-04"),
        _line("k1", "r2", "L2", "2026-01-02", "7.00"),
        _line("k1", "r4", "L1", "2026-01-02", "-9.00"),
        _line("k1", "r1", "L2", "2026-01-01", "-7.00"),
        _line("k1", "r5", "L1", "2026-01-02", "9.00"),
    ]
    found = validate_source(spec, read_source(write_csv(tmp_path / "a.csv", lines)), None)
    assert (found.n_source_rows, found.quarantine, found.unmapped) == (6, [], [])
    first, second = found.records
    assert first.input["case_id"] == "k1"
    records = first.input["records"]
    assert isinstance(records, list)
    assert records[0] == {
        "record_id": "r1",
        "date": "2026-01-01",
        "account": "quillmoor operating",
        "description": "fictional",
        "amount": {"amount_minor": -700, "currency": "USD"},
    }
    assert [r["record_id"] for r in records if isinstance(r, dict)] == [
        "r1",
        "r2",
        "r3",
        "r4",
        "r5",
    ]
    assert first.label == {"links": [["r1", "r2"], ["r4", "r5"]]}
    assert (second.input["case_id"], second.label) == ("k2", {"links": []})

    rng = random.Random(7)  # noqa: S311 - a fixed shuffle of test rows
    for _ in range(5):
        shuffled = rng.sample(lines, len(lines))
        table = read_source(write_csv(tmp_path / "b.csv", shuffled))
        again = validate_source(spec, table, None)
        assert [(r.row_id, r.input, r.label) for r in again.records] == [
            (r.row_id, r.input, r.label) for r in found.records
        ]

    # The mapping covers the record properties only: an ID column is never an input.
    money = {"amount_column": "amount", "currency_column": "record_id"}
    for inputs in (
        {"description": "case_id"},
        {"description": "record_id"},
        {"description": "link_id"},
        {"amount": money},
    ):
        leak = ImportMapping.model_validate({"inputs": inputs, "labels": {}})
        with pytest.raises(SubledgerError) as refused:
            validate_source(spec, read_source(tmp_path / "a.csv"), leak)
        assert "mapping_target_leak" in refused.value.message, inputs


def test_req_006_30_bad_case_is_quarantined_whole(tmp_path: Path) -> None:
    """A case with an unreviewed record, a repeated `record_id`, an invalid link or an invalid
    record MUST be quarantined whole, with no row value in the quarantine file or a message."""
    project = _project(tmp_path)
    mark = "ROWVALUE"

    def line(case: str, record: str, link: str, **over: str) -> dict[str, str]:
        base = _line(case, record, link, "2026-01-05", "987654.32")
        return {**base, "description": mark, **over}

    bad = [
        # (lines of the case, the offset of its first fault, reason, field)
        ([line("u", "u1", "none"), line("u", "u2", "")], 1, "unreviewed", "link_id"),
        ([line("p", "p1", "none"), line("p", "p1", "none")], 1, "record_id_repeated", "record_id"),
        ([line("s", "s1", "none"), line("s", "s2", "S1")], 1, "link_invalid", "link_id"),
        ([line("t", f"t{n}", "T1") for n in range(3)], 0, "link_invalid", "link_id"),
        ([line("x", "x1", "X1"), line("x", "x2", "X1")], 0, "link_invalid", "link_id"),
        ([line("y", "y1", "X1")], 0, "link_invalid", "link_id"),
        ([line("d", "d1", "none", date=mark)], 0, "schema_invalid", "date"),
        ([line("m", "m1", "none", amount=mark)], 0, "amount_unparsable", "amount"),
        ([line("n", "", "none")], 0, "schema_invalid", "record_id"),
        # One `record_id` in two cases rejects both.
        ([line("e", "e1", "none")], 0, "record_id_repeated", "record_id"),
        ([line("f", "f1", "none"), line("f", "e1", "none")], 1, "record_id_repeated", "record_id"),
        # Another spelling of `none` is not the word, and not a link either.
        ([line("g", "g1", "None"), line("g", "g2", "None")], 0, "link_invalid", "link_id"),
        ([line("h", "h1", " NONE ")], 0, "link_invalid", "link_id"),
        # An ID is never trimmed: a blank one is no ID, a padded one is refused.
        ([line("i", "i1", " "), line("i", "i2", " ")], 0, "unreviewed", "link_id"),
        ([line("j", "j1", "J1 "), line("j", "j2", "J1 ")], 0, "link_invalid", "link_id"),
        ([line("k", "k1", "none ")], 0, "link_invalid", "link_id"),
        ([line("o", "o1 ", "none")], 0, "schema_invalid", "record_id"),
        ([line("q", " ", "none")], 0, "schema_invalid", "record_id"),
    ]
    # A line with no usable `case_id` refuses the whole file: its case would be incomplete.
    for case_id in ("", " ", "c01 ", " c01"):
        with pytest.raises(SubledgerError) as refused:
            _carve(project, [*_history(), line(case_id, "z1", "none")])
        assert refused.value.code is ErrorCode.E_VALIDATION, case_id
        assert mark not in refused.value.message
        assert "987654" not in refused.value.message

    lines = _history()
    expected: list[tuple[int, str, str]] = []
    for members, offset, reason, field in bad:
        expected.append((len(lines) + offset + 1, reason, field))
        lines += members

    outcome = _carve(project, lines)
    result = outcome.data
    assert result is not None
    assert (result.n_source_rows, result.n_accepted, result.n_quarantined) == (len(lines), 10, 18)
    assert set(_visible(project, result.ds_id)) <= {f"c{n:02d}" for n in range(1, 11)}
    folder = project.paths().dataset_dir(TASK, result.ds_id)
    table = read_parquet((folder / "quarantine.parquet").read_bytes())
    assert table.columns == ["source_row", "reason_code", "field"]
    rejected = [(row["source_row"], row["reason_code"], row["field"]) for row in table.rows]
    assert rejected == expected
    said = f"{rejected}{outcome.warnings}{(folder / 'manifest.json').read_text(encoding='utf-8')}"
    assert mark not in said
    assert "987654" not in said

    # A Parquet NaN is no `link_id`, so two of them are not a link.
    spec = load_task_file(project.paths().task_dir(TASK) / "task.yaml")
    two = [_line("n", "n1", "", "2026-01-05"), _line("n", "n2", "", "2026-01-05")]
    columns: dict[str, list[object]] = {name: [row[name] for row in two] for name in two[0]}
    columns["link_id"] = [float("nan"), float("nan")]
    pq.write_table(pa.table(columns), tmp_path / "nan.parquet")
    found = validate_source(spec, read_source(tmp_path / "nan.parquet"), None)
    assert [(q.source_row, q.reason_code, q.field) for q in found.quarantine] == [
        (1, "unreviewed", "link_id")
    ]

    # A value that no row can hold names its own line, not the first line of its case.
    properties = spec.input_schema["properties"]
    assert isinstance(properties, dict)
    with_path = {**spec.input_schema, "properties": {**properties, "file_path": {"type": "string"}}}
    two = [
        {**_line("v", "v1", "none", "2026-01-05"), "file_path": "docs/a.pdf"},
        {**_line("v", "v2", "none", "2026-01-05"), "file_path": "/srv/b.pdf"},
    ]
    table = read_source(write_csv(tmp_path / "path.csv", two))
    found = validate_source(spec.model_copy(update={"input_schema": with_path}), table, None)
    assert [(q.source_row, q.reason_code, q.field) for q in found.quarantine] == [
        (2, "schema_invalid", None)
    ]


def test_req_006_31_latest_record_dates_the_case(tmp_path: Path) -> None:
    """A case MUST be in exactly one split, and with a time split its latest record MUST decide
    the split. A `record_id` in two cases MUST reject those cases, and an import after the carve
    MUST be refused."""
    project = _project(tmp_path)
    # The oldest record of all is in the case that ends last: its latest record puts it last.
    # Two more cases share a record, which would put it in two splits.
    shared = [
        _line("old", "same", "none", "2025-11-01"),
        _line("new", "same", "none", "2026-03-01"),
    ]
    lines = [*_history(), *_pair("late", "2025-12-01", "2026-02-01"), *shared]
    result = _carve(project, lines).data
    assert result is not None
    assert (result.n_train, result.n_dev, result.n_holdout) == (9, 1, 1)
    assert result.quarantine_by_reason == {"record_id_repeated": 2}
    splits = _visible(project, result.ds_id)
    assert splits == {**{f"c{n:02d}": "train" for n in range(1, 10)}, "c10": "dev"}

    # A new case could hold early records of the sealed case, so no later file is taken.
    datasets = project.paths().dataset_dir(TASK, result.ds_id).parent
    before = sorted(datasets.iterdir())
    source = write_csv(tmp_path / "later.csv", _pair("new-case", "2025-11-01", "2026-01-09"))
    request = ImportRequest(task=TASK, file=source, provenance="synthetic")
    with pytest.raises(SubledgerError) as refused:
        import_rows(project, request, environ={})
    assert refused.value.code is ErrorCode.E_VALIDATION
    assert sorted(datasets.iterdir()) == before

    # Neither a correction nor a profile is built for Match.
    spec = load_task_file(project.paths().task_dir(TASK) / "task.yaml")
    for call in (
        lambda: correct(project, TASK, "row_0", {"links": []}),
        lambda: profile_dataset(project, TASK, result.ds_id),
        lambda: profile_source(project, spec, source),
    ):
        with pytest.raises(SubledgerError) as unbuilt:
            call()
        assert unbuilt.value.code is ErrorCode.E_SHAPE_NOT_IMPLEMENTED


def test_req_006_32_usable_partitions(tmp_path: Path) -> None:
    """The carve of a Match task MUST apply the usable-partition rules of section 1.3a, and a
    Classify task MUST keep its hashes and rules."""
    one_day = [line for n in range(10) for line in _pair(f"c{n}", "2026-01-01", "2026-01-01")]
    # The latest case holds two links of one amount: four records, two links and one unit.
    tied = [*_pair("late", "2026-02-01", "2026-02-01")]
    tied += [{**line, "record_id": f"{line['record_id']}2", "link_id": "L-second"} for line in tied]
    for name, lines, minimums, code in (
        ("empty", one_day, (2, 1), "partition_empty"),
        ("small", _history(), (3, 1), "holdout_too_small"),
        ("units", [*_history(), *tied], (4, 2), "units_too_few"),
    ):
        project = _project(tmp_path / name, min_rows=minimums[0], min_units=minimums[1])
        with pytest.raises(SubledgerError) as caught:
            _carve(project, lines)
        assert caught.value.code is ErrorCode.E_HOLDOUT_TOO_SMALL
        assert caught.value.message.startswith(f"{code}:")

    # The generated file carves with the example task as it is, and repeats exactly.
    content = render_csv(generate_records())
    assert content == render_csv(generate_records())
    results = []
    for name in ("first", "second"):
        project = _project(tmp_path / name, min_rows=100, min_units=20)
        task_file = project.paths().task_dir(TASK) / "task.yaml"
        shutil.copyfile(EXAMPLE, task_file)
        source = tmp_path / name / "transfers.csv"
        source.write_bytes(content)
        request = CarveRequest(task=TASK, file=source, provenance="synthetic")
        results.append(carve(project, request, scorer_hash="sc_stub", environ={}).data)
    first, second = results
    assert first is not None
    assert second is not None
    assert (first.ds_id, first.n_accepted, first.n_missing_labels) == (second.ds_id, 200, 0)
    assert first.quarantine_by_reason == {}

    # Classify: the values that the code before Match gave for this file.
    project = make_project(tmp_path / "classify")
    path = write_task(project)
    source = write_csv(tmp_path / "classify.csv", synthetic_rows(40))
    request = CarveRequest(task="classify-expense", file=source, provenance="synthetic")
    kept = carve(project, request, scorer_hash="sc_stub", environ={}).data
    assert kept is not None
    assert spec_hash(load_task_file(path)) == "ts_3fac1190cbfea0b6"
    assert (kept.ds_id, kept.n_train, kept.n_dev, kept.n_holdout) == (
        "ds_b69a8897b57511b7",
        28,
        6,
        6,
    )
    folder = project.paths().dataset_dir("classify-expense", kept.ds_id)
    manifest = json.loads((folder / "manifest.json").read_bytes())
    assert manifest["partition_hashes"] == {
        "dev": "ph_1774d7af68e8aa90",
        "train": "ph_3d048d2509a2f028",
    }
    classify = project.protected().holdout_state("classify-expense").frozen
    assert classify is not None
    assert "first_record" not in classify.split

    # The earliest record of any holdout case is stored for the scorer, and nothing returns it.
    project = _project(tmp_path / "spanning")
    outcome = _carve(project, [*_history(20), *_pair("span", "2025-12-30", "2026-01-21")])
    frozen = project.protected().holdout_state(TASK).frozen
    assert frozen is not None
    assert frozen.split["first_record"] == "2025-12-30"
    assert "2025-12-30" not in outcome.model_dump_json()
    manifest = project.paths().dataset_dir(TASK, frozen.dataset_id) / "manifest.json"
    assert "2025-12-30" not in manifest.read_text("utf-8")


def test_req_006_34_match_cases_split_by_date(tmp_path: Path) -> None:
    """REQ-006-34 and REQ-006-31: with `dev_from` and `holdout_from` a case is dated by its
    latest record, and those dates are the frozen cutoffs."""
    project = _project(tmp_path / "p")
    task_file = project.paths().task_dir(TASK) / "task.yaml"
    text = task_file.read_text("utf-8")
    percents = "train: 70, dev: 15, holdout: 15"
    assert text.count(percents) == 1
    dates = "dev_from: '2026-01-06', holdout_from: '2026-01-09'"
    task_file.write_text(text.replace(percents, dates), "utf-8", newline="\n")
    lines = [
        *_history(),  # one case a day, c01 on 2026-01-01 to c10 on 2026-01-10
        *_pair("into-dev", "2026-01-05", "2026-01-06"),
        *_pair("into-holdout", "2026-01-09", "2026-01-08"),
    ]

    outcome = _carve(project, lines)

    assert outcome.data is not None
    assert (outcome.data.n_train, outcome.data.n_dev, outcome.data.n_holdout) == (5, 4, 3)
    visible = _visible(project, outcome.data.ds_id)
    assert visible == {f"c{n:02d}": "train" for n in range(1, 6)} | dict.fromkeys(
        ("c06", "c07", "c08", "into-dev"), "dev"
    )
    frozen = project.protected().holdout_state(TASK).frozen
    assert frozen is not None
    assert frozen.split["cutoff"] == {"dev_cut": "2026-01-06", "holdout_cut": "2026-01-09"}
    # The case `into-holdout` has a record dated before `holdout_from` (REQ-007-53).
    assert frozen.split["first_record"] == "2026-01-08"
    spec = load_task_file(project.paths().task_dir(TASK) / "task.yaml")
    assert earliest_day(spec, frozen) == date(2026, 1, 8)


def _jsonl(path: Path, lines: Sequence[dict[str, object]]) -> Path:
    path.write_text("".join(json.dumps(line) + "\n" for line in lines), "utf-8", newline="\n")
    return path


def test_req_006_33_match_json_lines(tmp_path: Path) -> None:
    """REQ-006-33 and REQ-006-30: a Match task reads JSON Lines as it reads CSV, and never reads
    an array or an object as text."""
    project = _project(tmp_path / "p")
    spec = load_task_file(project.paths().task_dir(TASK) / "task.yaml")
    lines = _history(6)
    csv_rows = validate_source(spec, read_source(write_csv(tmp_path / "a.csv", lines)), None)
    jsonl_rows = validate_source(spec, read_source(_jsonl(tmp_path / "a.jsonl", lines)), None)
    assert jsonl_rows.records == csv_rows.records
    assert jsonl_rows.quarantine == []

    broken: list[dict[str, object]] = [dict(line) for line in lines]
    broken[0]["record_id"] = ["secret"]  # line 1, case c01
    broken[2]["link_id"] = {"secret": 1}  # line 3, case c02
    broken[5]["description"] = ["secret"]  # line 6, case c03: a mapped column
    found = validate_source(spec, read_source(_jsonl(tmp_path / "b.jsonl", broken)), None)
    assert [(q.source_row, q.reason_code, q.field) for q in found.quarantine] == [
        (1, "schema_invalid", "record_id"),
        (3, "schema_invalid", "link_id"),
        (6, "schema_invalid", None),
    ]
    assert [r.input["case_id"] for r in found.records] == ["c04", "c05", "c06"]
    assert "secret" not in str(found.quarantine)

    for name, column, value, code in (
        ("case", "case_id", ["secret"], ErrorCode.E_VALIDATION),
        ("float", "amount", 10.5, ErrorCode.E_MONEY_FLOAT),
    ):
        refused_lines: list[dict[str, object]] = [dict(line) for line in lines]
        refused_lines[1][column] = value
        table = read_source(_jsonl(tmp_path / f"{name}.jsonl", refused_lines))
        with pytest.raises(SubledgerError) as refused:
            validate_source(spec, table, None)
        assert refused.value.code is code
        assert "secret" not in refused.value.message
        assert "10.5" not in refused.value.message

    carved = carve(
        project,
        CarveRequest(
            task=TASK, file=_jsonl(tmp_path / "c.jsonl", _history()), provenance="synthetic"
        ),
        scorer_hash="sc_stub",
        environ={},
    ).data
    assert carved is not None
    assert carved.n_accepted == 10
