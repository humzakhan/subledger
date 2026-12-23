"""`predict run` (SPEC-013 section 1.7)."""

import json

import pytest

from subledger.api import predict as predict_module
from subledger.backends.conformance import WORKER_GROUP
from subledger.backends.threshold import load_decision
from subledger.storage.project import Project
from tests.cli.conftest import TASK

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)


def test_req_013_19_predict_checks_and_needs_review(
    locked, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-013-19: `predict run` MUST validate inputs against `input_schema` (an error message
    never holds an input value), MUST flag `needs_review` with the same `decide` function and the
    same stored dev threshold that `eval run` uses, MUST return `E_NEEDS_REVIEW` (exit 6) when any
    item is flagged, and for a `local_only` task MUST return a `PredictSummary` with counts and a
    `result_ref` and print no label or input text."""
    project = locked()
    run_id = project.start()

    def predict(item: dict):
        return project.run(
            "predict", "run", "--task", TASK, "--run", run_id, "--input", json.dumps(item)
        )

    invalid = predict({"date": "2024-01-01", "description": 7_654_321})
    assert invalid.error_code == "E_VALIDATION"
    assert "/description" in invalid.envelope["errors"][0]["message"]
    assert "7654321" not in invalid.stdout + invalid.stderr

    seen: list[float] = []

    def never(confidence: float, threshold: float) -> bool:
        seen.append(threshold)
        return False

    monkeypatch.setattr(predict_module, "decide", never)
    flagged = predict({"date": "2024-01-01", "description": "alpha memo zulu"})
    assert flagged.code == 6
    assert flagged.error_code == "E_NEEDS_REVIEW"
    data = flagged.envelope["data"]
    assert (data["n_items"], data["n_needs_review"]) == (1, 1)
    assert "items" not in data
    for text in ("alpha", "bravo", "zulu"):
        assert text not in flagged.stdout + flagged.stderr
    artifacts = project.root / "runs" / run_id / "artifacts" / data["rung"]
    assert seen == [load_decision(artifacts).threshold]
    store = Project.open(project.root).protected().root
    saved = (store / "outputs" / TASK / f"{data['result_ref']}.jsonl").read_text(encoding="utf-8")
    assert "label" in saved


class _Fixed:
    """A predictor that answers both rows with full confidence, the second outside the set."""

    def predict(self, inputs: list[dict]) -> list[dict]:
        return [{"label": label, "confidence": 1.0} for label in ("alpha", "nope")]


def test_req_005_21_predict_checks_the_task_field(locked, monkeypatch: pytest.MonkeyPatch) -> None:
    """REQ-005-21: For a Classify task all three MUST run on every imported label and every
    `predict run` output without being listed in `task.yaml`, and a failing output MUST be
    `needs_review`."""
    project = locked(privacy_class="public")
    run_id = project.start()
    monkeypatch.setattr(predict_module, "load_predictor", lambda _directory: _Fixed())
    rows = [{"date": "2024-01-01", "description": "alpha memo"}] * 2

    result = project.run(
        "predict", "run", "--task", TASK, "--run", run_id, "--input", json.dumps(rows)
    )

    assert result.error_code == "E_NEEDS_REVIEW"
    items = result.envelope["data"]["items"]
    assert [(item["label"], item["needs_review"]) for item in items] == [
        ("alpha", False),
        ("nope", True),
    ]
