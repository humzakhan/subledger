"""SPEC-015 section 1.10: a chain that uses the model of another task. All data is synthetic."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import date

import pytest

from subledger.backends.base import ArtifactManifest
from subledger.core.types import JsonValue
from subledger.pipelines.builtin.tasks import (
    BLOCKS,
    KeepLabelsConfig,
    ScoredFacts,
    UpstreamFacts,
    check_v13,
)
from subledger.pipelines.types import LABELLED_ROWS, TABLE_TYPES, NoConfig
from subledger.shapes.enums import Shape

_CUT = date(2025, 3, 1)
_DATES = (
    "model.from_task needs both tasks to hold a locked holdout with a time split, and every "
    "train and dev record of this task to be dated before the holdout of the upstream task."
)


class _Model:
    """Reads `<label>|<confidence>` from the description and keeps what it was shown."""

    manifest: ArtifactManifest

    def __init__(self) -> None:
        self.seen: list[Mapping[str, JsonValue]] = []

    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]:
        self.seen.extend(inputs)
        parts = [str(item["description"]).split("|") for item in inputs]
        return [{"label": label, "confidence": float(score)} for label, score in parts]


def test_req_015_50_label_and_keep_blocks() -> None:
    """REQ-015-50: the two steps between the upstream model and the pairs."""
    label, keep = BLOCKS
    assert label.descriptor.outputs == {"rows": LABELLED_ROWS}
    assert LABELLED_ROWS in TABLE_TYPES
    assert keep.descriptor.inputs["rows"].accepts == [LABELLED_ROWS]
    assert label.apply is not None
    assert keep.apply is not None
    texts = {
        "r1": "Transfer|0.57",  # at the limit
        "r2": "Transfer|0.5699",  # under it
        "r3": "transfer|0.99",  # another label: case matters
        "r4": "Transfer |0.99",  # and so does a space
        "r5": "Card payment|1.0",
        "r6": "Überweisung|0.8",
        "r7": "Other|0.99",
    }
    records: list[JsonValue] = [{"record_id": i, "description": t} for i, t in texts.items()]
    cases: list[dict[str, JsonValue]] = [
        {"case_id": "c1", "records": records},
        {"case_id": "c2", "records": [{"record_id": "r8", "description": "Other|0.9"}]},
        {"case_id": "c3", "records": []},
    ]
    model = _Model()
    labelled = label.apply(NoConfig(), {"model": model}, cases)
    assert [case["case_id"] for case in labelled] == ["c1", "c2", "c3"]
    assert labelled[0]["records"] == records  # the labels sit beside the records
    # The model gets record fields only: no id, and nothing of the case.
    assert all(set(item) == {"description"} for item in model.seen)

    config = KeepLabelsConfig(
        labels=["Transfer", "Card payment", "Überweisung"], min_confidence_bp=5700
    )
    kept = keep.apply(config, {}, labelled)
    ids = [[r["record_id"] for r in case["records"]] for case in kept]  # type: ignore[index, union-attr]
    assert ids == [["r1", "r5", "r6"], [], []]  # no case is dropped
    assert [set(case) for case in kept] == [{"case_id", "records"}] * 3
    assert keep.apply(KeepLabelsConfig(labels=["Other"]), {}, labelled)[1]["records"]  # limit 0
    for wrong in ({"labels": []}, {"labels": ["a"], "min_confidence_bp": 10_001}):
        with pytest.raises(ValueError, match=r"labels|min_confidence_bp"):
            KeepLabelsConfig.model_validate(wrong)


def _upstream() -> UpstreamFacts:
    return UpstreamFacts(
        shape=Shape.CLASSIFY,
        succeeded=True,
        replay=False,
        run_spec_hash="up",
        spec_hash="up",
        frozen_spec_hash="up",
        split_method="time",
        first_holdout_day=_CUT,
        read_fields={"description": "string"},
    )


def _scored() -> ScoredFacts:
    return ScoredFacts(
        record_fields={"description": "string", "amount": "Money"},
        spec_hash="down",
        frozen_spec_hash="down",
        split_method="time",
        days=(date(2025, 1, 5), date(2025, 2, 28)),
    )


type _Up = Callable[[UpstreamFacts], UpstreamFacts | None]
type _Down = Callable[[ScoredFacts], ScoredFacts]

_FAULTS: list[tuple[str, _Up, _Down, str]] = [
    ("no_run", lambda u: None, lambda s: s, "needs a run of the task it names"),
    ("shape", lambda u: replace(u, shape=Shape.MATCH), lambda s: s, "Classify task"),
    ("failed", lambda u: replace(u, succeeded=False), lambda s: s, "did not succeed"),
    ("replay", lambda u: replace(u, replay=True), lambda s: s, "replay run"),
    ("run_spec", lambda u: replace(u, run_spec_hash="old"), lambda s: s, "frozen spec"),
    ("changed_spec", lambda u: replace(u, spec_hash="new"), lambda s: s, "frozen spec"),
    ("no_field", lambda u: u, lambda s: replace(s, record_fields={}), "'description'"),
    (
        "field_type",
        lambda u: u,
        lambda s: replace(s, record_fields={"description": "integer"}),
        "'description'",
    ),
    (
        "upstream_unlocked",
        lambda u: replace(u, frozen_spec_hash=None, split_method=None, first_holdout_day=None),
        lambda s: s,
        _DATES,
    ),
    ("upstream_random", lambda u: replace(u, split_method="random"), lambda s: s, _DATES),
    ("unknown_cut", lambda u: replace(u, first_holdout_day=None), lambda s: s, _DATES),
    (
        "scored_unlocked",
        lambda u: u,
        lambda s: replace(s, frozen_spec_hash=None, split_method=None),
        _DATES,
    ),
    ("scored_random", lambda u: u, lambda s: replace(s, split_method="random"), _DATES),
    ("scored_changed", lambda u: u, lambda s: replace(s, spec_hash="new"), _DATES),
    ("no_date", lambda u: u, lambda s: replace(s, days=(*s.days, None)), _DATES),
    ("on_the_cut", lambda u: u, lambda s: replace(s, days=(*s.days, _CUT)), _DATES),
    ("after_the_cut", lambda u: u, lambda s: replace(s, days=(date(2026, 1, 1),)), _DATES),
]


@pytest.mark.parametrize(
    ("upstream", "scored", "expected"),
    [case[1:] for case in _FAULTS],
    ids=[case[0] for case in _FAULTS],
)
def test_req_015_51_v13_refuses(upstream: _Up, scored: _Down, expected: str) -> None:
    """REQ-015-51: each condition of V13 refuses, and a date fault says nothing of a date."""
    assert check_v13(_upstream(), _scored()) == ()
    facts = upstream(_upstream())
    faults = check_v13(facts, scored(_scored()))
    assert len(faults) == 1
    assert expected in faults[0].text
    if expected == _DATES:
        assert (faults[0].text, faults[0].expected, faults[0].actual) == (_DATES, None, None)
    assert "2025" not in f"{faults} {facts}"  # the first holdout date is never shown
