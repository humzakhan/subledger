"""The gate as a pure function of the report (SPEC-007 section 1.4)."""

from subledger.scoring.models import (
    GateInputs,
    GateReason,
    GateReasonCode,
    GateResult,
    RungRow,
)

__all__ = ["replay_gate"]

_PLACES = 9  # comparisons use rounded values, so float noise cannot flip a tie


def _below(observed: float, required: float) -> bool:
    return round(observed, _PLACES) < round(required, _PLACES)


def _reason(
    code: GateReasonCode, metric: str, required: float, observed: float | None = None
) -> GateReason:
    return GateReason(metric=metric, required=required, observed=observed, code=code)


def _floor_reasons(inputs: GateInputs, candidate: RungRow, n_units: int) -> list[GateReason]:
    reasons: list[GateReason] = []
    for name, floor in sorted(inputs.floors.items()):
        metric = candidate.metrics.get(name)
        if metric is not None and metric.lower is not None:
            if _below(metric.lower, floor):
                reasons.append(_reason("below_floor", name, floor, metric.lower))
        # A unit bootstrap with too few units has no bound: `evidence_insufficient` covers it.
        elif metric is None or n_units >= inputs.min_units:
            reasons.append(_reason("metric_missing", name, floor))
    return reasons


def _baseline_reasons(
    inputs: GateInputs, candidate: RungRow, comparators: list[RungRow], n_units: int
) -> list[GateReason]:
    primary = inputs.primary
    listed = [rung for rung in inputs.comparators if rung != inputs.candidate]
    rows = {row.rung: row for row in comparators if row.rung in listed}
    reasons = [_reason("comparator_missing", rung, 0.0) for rung in listed if rung not in rows]
    if not listed:
        reasons.append(_reason("comparator_missing", primary, 0.0))
    values = [row.metrics[primary].value for row in rows.values() if primary in row.metrics]
    own = candidate.metrics.get(primary)
    if own is None or len(values) < len(rows):
        reasons.append(_reason("metric_missing", primary, inputs.baseline_margin))
    if own is None or not values:
        return reasons
    required = round(max(values), _PLACES) + inputs.baseline_margin
    if own.lower is None:
        if n_units >= inputs.min_units:
            reasons.append(_reason("metric_missing", primary, required))
    elif _below(own.lower, required):
        reasons.append(_reason("not_above_baseline", primary, required, own.lower))
    return reasons


def replay_gate(
    inputs: GateInputs,
    candidate: RungRow,
    comparators: list[RungRow],
    n_holdout: int,
    n_units: int,
) -> GateResult:
    """Return the verdict. Pure; the candidate never counts as a comparator (REQ-007-36)."""
    reasons = _floor_reasons(inputs, candidate, n_units)
    for reason in _baseline_reasons(inputs, candidate, comparators, n_units):
        if reason not in reasons:
            reasons.append(reason)
    if n_holdout < inputs.min_holdout_rows:
        reasons.append(
            _reason("holdout_too_small", "n_holdout", inputs.min_holdout_rows, n_holdout)
        )
    if n_units < inputs.min_units:
        reasons.append(_reason("evidence_insufficient", "n_units", inputs.min_units, n_units))
    automation = candidate.automation
    if automation.n_accepted == 0:
        reasons.append(_reason("no_automation", "n_accepted", 1, 0))
    coverage = automation.achieved_coverage.value
    if _below(coverage, inputs.coverage):
        reasons.append(
            _reason("coverage_below_minimum", "achieved_coverage", inputs.coverage, coverage)
        )
    return GateResult(passed=not reasons, reasons=reasons)
