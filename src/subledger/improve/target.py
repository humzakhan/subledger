"""The target check of the serving rung against the gate (SPEC-018 section 1.1)."""

from collections.abc import Sequence

from subledger.improve.models import State, TargetCheck
from subledger.scoring.models import COMPARATORS, DevMetrics
from subledger.taskspec.models import GateSpec

__all__ = ["check_target"]


def check_target(
    gate: GateSpec, primary: str, rungs: Sequence[DevMetrics], served: str, n_units: int
) -> tuple[State, list[TargetCheck]]:
    """`rungs` is the content of `dev_metrics.json`; `served` names its serving rung.

    `n_units` is the number of different group keys on dev.
    """
    model = next(item for item in rungs if item.rung == served)
    checks: list[TargetCheck] = []
    for name, required in sorted(gate.floors.items()):
        metric = model.metrics.get(name)
        lower = None if metric is None else metric.lower
        observed = 0.0 if metric is None else metric.value if lower is None else lower
        checks.append(
            TargetCheck(
                name=name,
                required=required,
                observed=observed,
                basis="value" if lower is None else "lower_bound",
                met=metric is not None and observed >= required,
            )
        )
    filed = model.automation.n_accepted
    share = filed / model.automation.n if model.automation.n else 0.0
    checks.append(
        TargetCheck(
            name="coverage",
            required=gate.coverage,
            observed=share,
            basis="value",
            met=filed > 0 and share >= gate.coverage,
        )
    )
    others = [
        item.metrics[primary].value
        for item in rungs
        if item.rung in COMPARATORS and item.rung != served and primary in item.metrics
    ]
    if others:
        best = max(others)
        mine = model.metrics.get(primary)
        checks.append(
            TargetCheck(
                name="baseline_margin",
                required=gate.baseline_margin,
                observed=0.0 if mine is None else mine.value - best,
                basis="value",
                # The same comparison as the planner, so rounding cannot split them.
                met=mine is not None and mine.value >= best + gate.baseline_margin,
            )
        )
    enough = n_units >= gate.min_units
    checks.append(
        TargetCheck(
            name="units",
            required=float(gate.min_units),
            observed=float(n_units),
            basis="value",
            met=enough,
        )
    )
    if not enough:
        return "too_few_rows", checks
    return ("meets_target" if all(c.met for c in checks) else "below_target"), checks
