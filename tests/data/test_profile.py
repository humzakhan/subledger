"""REQ-006-20 and 006-27. All data is synthetic."""

from pathlib import Path

from subledger.data.profile import profile_dataset, profile_source
from subledger.taskspec.loader import load_task_file
from subledger.testing.leakscan import scan
from tests.data.conftest import TASK, Carved


def test_req_006_20_profile_has_no_holdout_label_counts(carved: Carved) -> None:
    """REQ-006-20: `profile_dataset` MUST return `label_counts` over train and dev rows only and
    MUST NOT include any per-label count of holdout rows."""
    profile = profile_dataset(carved.project, TASK, carved.ds_id)
    visible = carved.rows[:34]  # one row a day, so the last six are the holdout
    assert (profile.n_train, profile.n_dev, profile.n_holdout) == (28, 6, 6)
    assert profile.n_rows_visible == 34
    assert profile.label_counts == {
        label: sum(1 for row in visible if row["category"] == label)
        for label in ("meals", "software", "travel")
    }
    assert sum(profile.label_counts.values()) == 34
    assert set(profile.model_dump()) == {
        "n_rows_visible",
        "n_train",
        "n_dev",
        "n_holdout",
        "label_counts",
        "quarantine_by_reason",
        "provenance",
    }


def test_req_006_27_precarve_profile_is_aggregate_only(carved: Carved, tmp_path: Path) -> None:
    """REQ-006-27: `data.profile` on a source file before carve MUST return only the row count,
    field names, per-field empty counts, label coverage, the number of classes and a balance band
    (`balanced`, `skewed`, `very_skewed`), with no class name, per-class count or row value."""
    spec = load_task_file(carved.project.paths().task_dir(TASK) / "task.yaml")
    row = {"date": "2026-01-01", "amount": "1.00", "currency": "USD"}
    rows = [
        {**row, "description": f"SENTINELROW {number}", "category": label}
        for number, label in enumerate(["SENTINELCLASSA"] * 8 + ["SENTINELCLASSB", ""])
    ]
    source = carved.csv(rows, "new.csv")
    profile = profile_source(carved.project, spec, source)
    assert profile.model_dump() == {
        "n_rows": 10,
        "fields": ["date", "amount", "currency", "description", "category"],
        "empty_counts": {
            "date": 0,
            "amount": 0,
            "currency": 0,
            "description": 0,
            "category": 1,
        },
        "label_coverage_bp": 9000,
        "n_classes": 2,
        "balance": "skewed",
    }
    text = profile.model_dump_json()
    assert "SENTINEL" not in text
    assert not scan(carved.project.root / "data", ["SENTINEL"])
    for counts, balance in (
        ((3, 1), "skewed"),  # exactly 3 times
        ((29, 10), "balanced"),  # just under 3 times
        ((99, 10), "skewed"),  # just under 10 times
        ((10, 1), "very_skewed"),  # exactly 10 times
        ((4,), "very_skewed"),  # one class
    ):
        labelled = [f"class {index}" for index, n in enumerate(counts) for _ in range(n)]
        source = carved.csv(
            [{**row, "description": "x", "category": label} for label in labelled], "bands.csv"
        )
        found = profile_source(carved.project, spec, source)
        assert (found.n_classes, found.balance) == (len(counts), balance), counts
