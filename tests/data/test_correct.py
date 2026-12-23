"""REQ-006-26. All data is synthetic."""

import json
from datetime import date
from pathlib import Path

from pydantic import JsonValue

from subledger.core.ids import content_id
from subledger.data import materialize, select_rows
from subledger.data.corrections import correct
from subledger.data.profile import profile_dataset
from subledger.storage.parquet import read_parquet
from tests.data.conftest import GROUP, TASK, Carved, dated


def _labels(carved: Carved, out: Path) -> dict[str, str]:
    """What a run would train on: the label of each description."""
    selection = select_rows(carved.project, TASK, [carved.ds_id])
    files = materialize(carved.project, selection, out)
    found: dict[str, str] = {}
    for path in (files.train_path, files.dev_path):
        for row in read_parquet(path).rows:
            description = str(json.loads(str(row["input_json"]))["description"])
            found[description] = str(json.loads(str(row["label_json"]))["category"])
    return found


def test_req_006_26_correction_never_reveals_holdout(tmp_path: Path) -> None:
    """REQ-006-26: `data.correct` MUST take a `row_id`, MUST apply the correction (a row that
    keeps the split and provenance of its source row; the post-lock exclusion rule of REQ-006-15
    is not re-applied to it) only when that ID is a train or dev row already visible to the
    agent, MUST queue every other ID for a person without applying it, MUST decide which from
    the visible rows alone without reading the protected store, MUST never write to the
    protected store, MUST return the same response in both cases, and MUST make an applied
    correction supersede its source row in `select_rows`; the test MUST submit the same
    correction over neighbouring holdouts and find all observable agent state identical."""
    probe = Carved(tmp_path / "probe", split=GROUP)
    bucketed = probe.project.protected().bucket
    names = (f"neighbour {number}" for number in range(1000))
    in_holdout = (name for name in names if bucketed(content_id("gr", [name])) >= 85)
    other, payee = next(in_holdout), next(in_holdout)
    extra = dated(date(2026, 3, 1), 0, payee=payee)
    # Two holdouts of one size that differ in one row: its payee.
    plain, held = (
        Carved(tmp_path / name, split=GROUP, rows=[*probe.rows, row])
        for name, row in (("without", {**extra, "description": other}), ("with", extra))
    )
    both = (plain, held)

    # The id of the row that only one holdout has. Its id follows from its content.
    money: JsonValue = {"amount_minor": 150, "currency": "USD"}
    input_obj: dict[str, JsonValue] = {
        "date": extra["date"],
        "description": payee,
        "amount": money,
    }
    hidden = content_id(
        "row",
        {
            "i": content_id("in", input_obj),
            "l": content_id("lb", {"category": "meals"}),
        },
    )
    before = select_rows(plain.project, TASK, [plain.ds_id])
    train_id = before.train_ids[0]
    protected = [c.project.protected().holdout_state(TASK) for c in both]

    responses = [
        [
            correct(c.project, TASK, row_id, {"category": label}).model_dump()
            for row_id, label in (
                (hidden, "travel"),
                (train_id, "travel"),
                (train_id, "software"),  # the latest correction wins
            )
        ]
        for c in both
    ]
    assert responses[0] == responses[1]
    assert responses[0][0] == {"task": TASK, "row_id": hidden, "status": "received"}
    assert [c.project.protected().holdout_state(TASK) for c in both] == protected

    selections = [select_rows(c.project, TASK, [c.ds_id]) for c in both]
    assert selections[0].dataset_hash == selections[1].dataset_hash != before.dataset_hash
    assert selections[0].train_ids == selections[1].train_ids
    assert selections[0].dev_ids == before.dev_ids
    assert len(selections[0].train_ids) == len(before.train_ids)
    assert train_id not in selections[0].train_ids
    assert selections[0].n_conflicts_dropped == 0
    dev_id = before.dev_ids[0]
    for c in both:  # a corrected dev row stays in dev
        correct(c.project, TASK, dev_id, {"category": "travel"})
    selections = [select_rows(c.project, TASK, [c.ds_id]) for c in both]
    assert selections[0].dataset_hash == selections[1].dataset_hash
    assert len(selections[0].dev_ids) == len(before.dev_ids)
    assert dev_id not in selections[0].dev_ids
    assert not set(selections[0].dev_ids) & set(selections[0].train_ids)
    profiles = [profile_dataset(c.project, TASK, c.ds_id) for c in both]
    visible_counts = [
        (p.n_rows_visible, p.n_train, p.n_dev, p.n_holdout, p.label_counts) for p in profiles
    ]
    assert visible_counts[0] == visible_counts[1]
    labels = [_labels(c, tmp_path / f"out-{number}") for number, c in enumerate(both)]
    assert labels[0] == labels[1]
    assert list(labels[0].values()).count("software") > 0
    assert payee not in labels[0]
    for c in both:
        queue = c.project.root / "data" / TASK / "correction_queue.jsonl"
        queued = [json.loads(line) for line in queue.read_text("utf-8").splitlines()]
        assert queued == [{"row_id": hidden, "correct_output": {"category": "travel"}}]
