"""REQ-006-16. All data is synthetic."""

from pathlib import Path

import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.data import CarveRequest, carve
from subledger.testing.project import (
    make_project,
    synthetic_rows,
    write_csv,
    write_task,
)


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
    outcome = carve(project, request, scorer_hash="sc_stub")

    assert outcome.data is not None
    assert outcome.data.model_dump(exclude={"ds_id"}) == {
        "already_imported": False,
        "n_source_rows": 40,
        "n_accepted": 40,
        "n_train": 28,
        "n_dev": 6,
        "n_holdout": 6,
        "n_excluded": 0,
        "n_quarantined": 0,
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
