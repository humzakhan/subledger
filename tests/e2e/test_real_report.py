"""Gate part 2: check the two files the owner attaches (SPEC-004 REQ-004-22)."""

import os
from pathlib import Path
from typing import Literal

import pytest
from pydantic import BaseModel, ConfigDict, Field

_REPO = Path(__file__).resolve().parents[2]
_RUNBOOK = _REPO / "docs/exercises/real-export-runbook.md"
_METRICS = {"accuracy", "macro_f1", "accuracy_at_coverage"}


class _Model(BaseModel):
    # The report has more fields than are checked here. Errors never echo the file's content.
    model_config = ConfigDict(extra="ignore", strict=True, hide_input_in_errors=True)


class _Metric(_Model):
    lower: float = Field(ge=0.0, le=1.0)
    upper: float = Field(ge=0.0, le=1.0)
    interval: Literal["wilson", "unit_bootstrap"]


class _Row(_Model):
    rung: str
    metrics: dict[str, _Metric]


class _Delta(_Model):
    value: float  # a negative increment is a valid result


class _Increment(_Model):
    versus: Literal["payee_lookup"]
    reviews_saved_per_100: _Delta
    accepted_errors_per_100: _Delta


class _Split(_Model):
    method: Literal["time"]


class _Report(_Model):
    report_id: str = Field(pattern=r"^rep_[0-9a-f]{16}$")
    evidence: Literal["real"]
    tier: Literal["T0", "T1", "T2"]
    scorer_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    split: _Split
    candidate: _Row
    baselines: list[_Row]
    increment: _Increment


class _Decision(_Model):
    decision: Literal[
        "ship_lookup_rules", "investigate_missing_context", "test_higher_rung", "stop"
    ]
    report_id: str


def test_req_004_22_real_report_shape_when_provided() -> None:
    """REQ-004-22: the repository MUST contain the runbook and a test that validates the files
    named by `SUBLEDGER_REAL_REPORT` and `SUBLEDGER_REAL_DECISION` (skipped when unset)."""
    runbook = _RUNBOOK.read_text(encoding="utf-8")
    for part in ("Column checklist", "--provenance real", "split.method: time", "eval run"):
        assert part in runbook

    report_path = os.environ.get("SUBLEDGER_REAL_REPORT")
    if not report_path:
        pytest.skip("SUBLEDGER_REAL_REPORT is unset: the owner runs this, not CI")
    decision_path = os.environ.get("SUBLEDGER_REAL_DECISION")
    assert decision_path, "SUBLEDGER_REAL_REPORT is set, so SUBLEDGER_REAL_DECISION must be too"

    report = _Report.model_validate_json(Path(report_path).read_bytes())
    assert report.candidate.rung == "tfidf_logreg"
    assert {row.rung for row in report.baselines} == {"majority", "keyword_rules", "payee_lookup"}
    for row in (report.candidate, *report.baselines):
        assert set(row.metrics) >= _METRICS

    decision = _Decision.model_validate_json(Path(decision_path).read_bytes())
    assert decision.report_id == report.report_id
