"""Synthetic acceptance tests for the dataset readiness report."""

import json
from pathlib import Path
from typing import Any

from subledger.replay.readiness import ReadinessRow, describe
from tests.cli.conftest import TASK, Cli, carve_project, cli

__all__ = ["cli"]

_MARKER = "zzfinal"


def _rows(month: str, category: str, count: int, split: str = "train") -> list[ReadinessRow]:
    return [
        ReadinessRow(split=split, day=f"{month}-{1 + i % 28:02d}", category=category, missing=())
        for i in range(count)
    ]


def _history() -> list[ReadinessRow]:
    """April is a gap, May is tiny, `charlie` has two early rows and `delta` has none."""
    rows = [*_rows("2024-01", "alpha", 100), *_rows("2024-01", "charlie", 2)]
    for month in ("2024-02", "2024-03", "2024-06", "2024-07"):
        rows += _rows(month, "alpha", 40) + _rows(month, "bravo", 40)
    rows += _rows("2024-05", "bravo", 3)
    rows += _rows("2024-08", "alpha", 100, "dev") + _rows("2024-08", "delta", 9, "dev")
    return rows


def _describe(rows: list[ReadinessRow]) -> dict[str, Any]:
    report = describe(
        rows, fields=("date",), categories=("alpha", "bravo", "charlie", "delta"),
        chronological=True,
    )  # fmt: skip
    return report.model_dump(mode="json")


def test_req_016_43_visible_totals_and_unknown_provenance(tmp_path: Path, cli: Cli) -> None:
    """REQ-016-43: `data readiness` MUST report the visible train and dev totals, field
    completeness and provenance from train and dev rows only, MUST mark unrecorded facts
    `unknown`, and MUST name the isolation tier and scorer code hash."""
    root, carve = carve_project(cli, tmp_path, ("--json",), holdout_marker=_MARKER)

    result = cli("data", "readiness", "--task", TASK, "--project", str(root), "--json")

    assert result.code == 0, result.stdout
    data = result.envelope["data"]
    carved = carve.envelope["data"]
    assert (data["n_train"], data["n_dev"]) == (carved["n_train"], carved["n_dev"])
    assert data["n_visible"] == carved["n_train"] + carved["n_dev"]
    assert {f["field"]: f["n_missing"] for f in data["fields"]}["date"] == 0
    assert data["provenance"] == "synthetic"
    assert data["source_completeness"] == data["month_reuse"] == "unknown"
    assert data["isolation_tier"] == "T1"
    assert data["scorer_hash"]
    assert "holdout" not in json.dumps(data)
    assert _MARKER not in result.stdout


def test_req_016_44_every_month_is_listed() -> None:
    """REQ-016-44: The readiness report MUST list every calendar month of the visible range with
    its coverage and whether it can be a test month, and MUST keep each month that cannot with
    its reason."""
    data = _describe(_history())

    months = {m["month"]: m for m in data["months"]}
    assert list(months) == [f"2024-{m:02d}" for m in range(1, 9)]
    assert months["2024-04"]["status"] == "no_rows"
    assert months["2024-04"]["n_rows"] == 0
    assert months["2024-05"]["status"] == "too_few_test"
    assert months["2024-03"]["status"] == "too_few_train"
    assert months["2024-06"]["status"] == "too_few_tune"
    assert months["2024-08"]["status"] == "usable"
    assert months["2024-06"]["train_through"] == "2024-03"
    assert months["2024-06"]["n_earlier_months"] == 3
    assert months["2024-06"]["n_days_with_rows"] == 28
    assert data["decision_months"] == ["2024-08"]


def test_req_016_45_categories_by_earlier_history() -> None:
    """REQ-016-45: For each month whose train part holds no withheld month, the readiness report
    MUST count the configured categories by their earlier rows and MUST list the missing and rare
    ones, using no row of that month or later for those counts; for every other month it MUST
    withhold the audit."""
    # Without the 3 rows of May no month is withheld.
    rows = [row for row in _history() if not str(row.day).startswith("2024-05")]
    months = {m["month"]: m for m in _describe(rows)["months"]}

    august = months["2024-08"]  # trains on January to May
    assert august["categories_by_earlier_rows"] == {"0": 1, "1-4": 1, "5-9": 0, "10+": 2}
    assert august["missing_categories"] == [3]
    assert august["rare_categories"] == [2]
    assert august["n_rows_missing_category"] == 9
    assert august["n_rows_rare_category"] == 0
    assert months["2024-03"]["missing_categories"] == [0, 1, 2, 3]  # no earlier train part


def test_req_016_46_small_cells_and_names_are_withheld(tmp_path: Path, cli: Cli) -> None:
    """REQ-016-46: The readiness report MUST withhold small row counts and every total or
    statistic that gives one back, MUST take no option that changes a threshold, the tuning
    length or the row selection, MUST leave out category names for a `local_only` task, and MUST
    hold no row ID, row text or field value."""
    data = _describe(_history())
    months = {m["month"]: m for m in data["months"]}

    hidden = [name for name, month in months.items() if month["n_rows"] is None]
    assert "2024-05" in hidden
    assert len(hidden) == 2  # a second month, so the total does not give the first one back
    assert months["2024-05"]["n_days_with_rows"] is None
    assert months["2024-08"]["n_earlier_rows_at_least"] == sum(
        month["n_rows"] or 0 for name, month in months.items() if name < "2024-06"
    )

    # F-33-02: months of 1, 5 and 40 rows. No total may give the 1 and the 5 back.
    few = [*_rows("2024-01", "alpha", 1), *_rows("2024-02", "alpha", 5)]
    report = _describe([*few, *_rows("2024-03", "alpha", 40)])
    assert [month["n_rows"] for month in report["months"]] == [None, None, 40]
    assert report["n_visible"] is report["n_train"] is report["n_dev"] is None
    assert report["fields"] == [{"field": "date", "n_present": None, "n_missing": None}]

    # A month with 3 train rows: the split totals would give them back.
    split = [*_rows("2024-01", "alpha", 40), *_rows("2024-02", "alpha", 3)]
    report = _describe([*split, *_rows("2024-02", "alpha", 20, "dev")])
    assert (report["n_visible"], report["n_train"], report["n_dev"]) == (63, None, None)

    # A withheld month never counts toward a threshold: 96 published rows and 4 withheld ones.
    edge = [*_rows("2024-01", "alpha", 4), *_rows("2024-02", "alpha", 40)]
    edge += _rows("2024-03", "bravo", 56) + _rows("2024-04", "alpha", 40)
    edge += _rows("2024-05", "alpha", 60) + _rows("2024-06", "alpha", 60)
    by_name = {month["month"]: month for month in _describe(edge)["months"]}
    assert by_name["2024-01"]["n_rows"] is by_name["2024-02"]["n_rows"] is None
    assert by_name["2024-06"]["n_earlier_rows_at_least"] == 56
    assert by_name["2024-06"]["status"] == "too_few_train"

    # F-33-04: January has 1 row and is withheld. May trains on January and February, so a
    # "5-9" bin beside the 8 published rows of February would give the 1 back.
    support = _rows("2024-01", "alpha", 1)
    support += _rows("2024-02", "alpha", 8) + _rows("2024-03", "alpha", 5)
    support += _rows("2024-04", "bravo", 8) + _rows("2024-05", "bravo", 9)
    by_name = {month["month"]: month for month in _describe(support)["months"]}
    may = by_name["2024-05"]
    assert by_name["2024-01"]["n_rows"] is by_name["2024-03"]["n_rows"] is None
    assert (may["train_through"], may["n_earlier_rows_at_least"]) == ("2024-02", 8)
    for audit in (
        "categories_by_earlier_rows",
        "missing_categories",
        "rare_categories",
        "n_rows_missing_category",
        "n_rows_rare_category",
    ):
        assert may[audit] is None, audit
    # A history with no withheld month keeps its audit.
    assert by_name["2024-03"]["categories_by_earlier_rows"] == {
        "0": 4, "1-4": 0, "5-9": 0, "10+": 0,
    }  # fmt: skip

    root, _carve = carve_project(cli, tmp_path, ("--json",))
    for option, value in (("--min-test", "4"), ("--tune-months", "1"), ("--dataset", "ds_0")):
        refused = cli(
            "data", "readiness", "--task", TASK, option, value, "--project", str(root), "--json"
        )
        assert refused.code == 2, option  # F-33-01, F-33-03
    result = cli("data", "readiness", "--task", TASK, "--project", str(root), "--json")
    assert result.code == 0, result.stdout
    assert result.envelope["data"]["category_names"] is None
    for private in ("alpha", "bravo", "birch", "row_", "2024-01-01"):
        assert private not in result.stdout
