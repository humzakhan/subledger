"""The state of the target check and what the planner does with it. SYNTHETIC numbers."""

from subledger.backends.base import Capabilities
from subledger.hardware.profile import HardwareProfile
from subledger.improve.target import check_target
from subledger.planner import DataProfile, RunSummary, plan
from subledger.presets.loader import load_presets
from subledger.registry.loader import load_registry
from subledger.scoring.metrics import Scored, score_rung
from subledger.scoring.models import DevMetrics
from subledger.taskspec.models import GateSpec

_GATE = GateSpec(
    floors={"accuracy": 0.5},
    coverage=0.5,
    max_accepted_error=0.1,
    min_holdout_rows=5,
    min_units=3,
)


def _rung(filed: int, n: int = 100) -> DevMetrics:
    """Every prediction is right and `filed` of `n` rows are filed."""
    confidences = [1.0] * filed + [0.0] * (n - filed)
    scored = Scored.at_threshold("tfidf_logreg", ["a"] * n, confidences, 0.5)
    row = score_rung(["a"] * n, scored, ["a", "b"])
    return DevMetrics(
        rung="tfidf_logreg",
        n_dev=n,
        dev_correct=n,
        threshold=0.5,
        metrics=row.metrics,
        automation=row.automation,
    )


def test_req_018_02_coverage_only_miss_is_below() -> None:
    state, checks = check_target(_GATE, "accuracy", [_rung(40)], "tfidf_logreg", 10)
    assert state == "below_target"
    assert [check.name for check in checks if not check.met] == ["coverage"]
    state, _ = check_target(_GATE, "accuracy", [_rung(60)], "tfidf_logreg", 10)
    assert state == "meets_target"


def test_req_018_03_planner_continues_below_target() -> None:
    task = load_presets()[0].task
    gate = task.gate.model_copy(update={"floors": {"macro_f1": 0.5}, "coverage": 0.8})
    task = task.model_copy(update={"gate": gate})
    hardware = HardwareProfile(
        os="linux",
        arch="x86_64",
        accelerator="cpu",
        accelerator_ready=True,
        cpu_cores=8,
        ram_mb=64_000,
        ram_known=True,
        vram_mb=None,
        detected_at="2026-12-23T00:00:00Z",
    )
    backend = Capabilities(
        name="local-cpu",
        version="0.0-synthetic",
        data_leaves_machine=False,
        requires_network=False,
        methods=["majority", "keyword_rules", "payee_lookup", "tfidf_logreg"],
        hardware=["cpu"],
        max_params=9_000_000_000,
        supports_cancel=True,
        supports_logs=True,
        ready=True,
        not_ready_reason=None,
    )
    data = DataProfile(n_train=60, n_val=20, label_counts={"a": 60}, provenance="synthetic")

    def next_order(coverage: float) -> int | None:
        run = RunSummary(
            run_id="run_synthetic",
            rung_order=3,
            primary_metric="macro_f1",
            dev_primary=0.9,
            cost_micro_usd=0,
            dev_metrics={"macro_f1": 0.9, "coverage": coverage},
        )
        return plan(task, data, hardware, load_registry(), [run], {"local-cpu": backend}).next_order

    assert next_order(0.9) is None  # finished
    assert next_order(0.4) == 3  # accurate, but it files too little
