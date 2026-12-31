"""Counts and descriptive curves for a saved monthly replay (SPEC-016 section 1.10)."""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import groupby
from math import sqrt
from typing import Literal

from subledger.replay.diagnostic_types import (
    DiagnosticInputs,
    EvaluationRow,
    is_publishable,
    safe_count,
)

type Arm = Literal["original", "reranked"]
_ARMS: tuple[Arm, ...] = ("original", "reranked")
_COVERAGE_TARGETS = (600, 700, 800, 900, 950, 990, 996)
_ACCURACY_TARGETS = (985, 990, 995, 996)
_FIRST_WINDOWS = 5
_TOTAL_WINDOWS = 8
_TARGET_SCALE = 1000


def confusion(rows: Sequence[EvaluationRow], *, min_group: int) -> dict[str, dict[str, object]]:
    """Show off-diagonal confusion cells and their concentration among errors."""
    report: dict[str, dict[str, object]] = {}
    for arm in _ARMS:
        cells = Counter(
            (row.reference, row.original if arm == "original" else row.reranked) for row in rows
        )
        errors = sum(n for (ref, pred), n in cells.items() if ref != pred)
        published: list[tuple[int, int, int]] = [
            (ref, pred, n) for (ref, pred), n in cells.items() if n >= min_group
        ]
        published.sort(key=lambda cell: (-cell[2], cell[0], cell[1]))
        for off_diagonal in (False, True):
            group = [cell for cell in published if (cell[0] != cell[1]) == off_diagonal]
            total = errors if off_diagonal else len(rows) - errors
            if group and not is_publishable(total - sum(cell[2] for cell in group), min_group):
                published.remove(group[-1])
        leading = [n for ref, pred, n in published if ref != pred][:5]
        leading_sum = sum(leading)
        safe_errors = safe_count(errors, len(rows), min_group)
        report[arm] = {
            "errors": safe_errors,
            "cells": [
                {"reference": ref, "prediction": pred, "rows": n} for ref, pred, n in published
            ],
            "leading_error_pairs": len(leading),
            "leading_error_share": (
                leading_sum / errors
                if errors
                and safe_errors is not None
                and safe_count(leading_sum, errors, min_group) is not None
                else None
            ),
        }
    return report


def overlap(
    universe: frozenset[str], masks: Mapping[str, frozenset[str]], *, min_group: int
) -> dict[str, object]:
    """Withhold summaries that distinguish any row in a tiny joint membership group."""
    groups: Counter[tuple[str, ...]] = Counter(
        tuple(name for name in sorted(masks) if row in masks[name]) for row in universe
    )
    small = [signature for signature, size in groups.items() if size < min_group]

    def publish(required: frozenset[str]) -> int | None:
        # When a tiny signature intersects a published side, a family of intersecting
        # summaries can reconstruct it. Restrict each side to whole publishable atoms.
        if any(required.issubset(signature) for signature in small):
            return None
        count = sum(size for signature, size in groups.items() if required.issubset(signature))
        return safe_count(count, len(universe), min_group)

    def intersection(first: str, second: str) -> int | None:
        left, right = masks[first] & universe, masks[second] & universe
        parts = (left - right, right - left, universe - (left | right))
        if not all(is_publishable(len(part), min_group) for part in parts):
            return None
        return publish(frozenset({first, second}))

    return {
        "signal_counts": {name: publish(frozenset({name})) for name in sorted(masks)},
        "intersections": {
            first: {
                second: intersection(first, second) for second in sorted(masks) if second > first
            }
            for first in sorted(masks)
        },
    }


def rerank_summary(
    rows: Sequence[EvaluationRow], *, min_group: int
) -> tuple[dict[str, object], dict[str, frozenset[str]]]:
    model = [row for row in rows if row.model_routed]
    wrong = [row for row in model if row.original != row.reference]
    correct = len(model) - len(wrong)
    reachable = sum(row.shortlist_hit is True for row in wrong)
    rescues = frozenset(row.row_id for row in wrong if row.reranked == row.reference)
    regressions = frozenset(
        row.row_id for row in model if row.original == row.reference != row.reranked
    )
    fitted = sum(row.rerank_fitted for row in model)
    parts = (len(rescues), len(wrong) - len(rescues), len(regressions), correct - len(regressions))
    transitions_safe = all(is_publishable(n, min_group) for n in parts)
    visible_wrong = safe_count(len(wrong), len(model), min_group)
    visible_reachable = (
        safe_count(reachable, len(wrong), min_group) if visible_wrong is not None else None
    )
    masks = (
        {"rerank_rescue_original": rescues, "rerank_regression_original": regressions}
        if transitions_safe
        else {}
    )
    return {
        "model_routed": safe_count(len(model), len(rows), min_group),
        "model_routed_fallback": safe_count(len(model) - fitted, len(model), min_group),
        "original_wrong": visible_wrong,
        "original_wrong_shortlist_reachable": visible_reachable,
        "original_correct": safe_count(correct, len(model), min_group),
        "rescues": len(rescues) if transitions_safe else None,
        "rescues_per_all_original_wrong": (
            _fraction(len(rescues), len(wrong), min_group) if transitions_safe else None
        ),
        "rescues_per_reachable_original_wrong": (
            _fraction(len(rescues), visible_reachable, min_group)
            if transitions_safe and visible_reachable is not None
            else None
        ),
        "regressions": len(regressions) if transitions_safe else None,
        "regressions_per_original_correct": (
            _fraction(len(regressions), correct, min_group) if transitions_safe else None
        ),
    }, masks


def _fraction(count: int, total: int, minimum: int) -> float | None:
    return (
        count / total
        if total >= minimum and safe_count(count, total, minimum) is not None
        else None
    )


@dataclass(frozen=True, slots=True)
class _Result:
    n: int
    right: int

    def publish(self, total: int, minimum: int) -> dict[str, object]:
        count = safe_count(self.n, total, minimum)
        accuracy = _fraction(self.right, self.n, minimum) if count is not None else None
        return {
            "n_filed": count,
            "coverage": count / total if total and count is not None else None,
            "n_correct": self.right if accuracy is not None else None,
            "n_errors": self.n - self.right if accuracy is not None else None,
            "accuracy": accuracy,
            "reviews_per_500": 500 * (total - count) / total
            if total and count is not None
            else None,
            "wilson_95": _wilson(self.right, self.n) if accuracy is not None else None,
        }


def _wilson(right: int, total: int) -> tuple[float, float]:
    z = 1.959963984540054
    p = right / total
    denominator = 1 + z**2 / total
    midpoint = (p + z**2 / (2 * total)) / denominator
    half = z * sqrt((p * (1 - p) + z**2 / (4 * total)) / total) / denominator
    return max(0.0, midpoint - half), min(1.0, midpoint + half)


def _scored(rows: Sequence[EvaluationRow], arm: Arm) -> list[tuple[float, bool]] | None:
    found: list[tuple[float, bool]] = []
    for row in rows:
        score, label = (
            (row.original_score, row.original)
            if arm == "original"
            else (row.reranked_score, row.reranked)
        )
        if score is None:
            return None
        found.append((score, label == row.reference))
    return sorted(found, reverse=True)


def _recorded(rows: Sequence[EvaluationRow], arm: Arm) -> _Result:
    filed = [
        row for row in rows if (row.original_filed if arm == "original" else row.reranked_filed)
    ]
    return _Result(
        len(filed),
        sum(
            row.reference == (row.original if arm == "original" else row.reranked) for row in filed
        ),
    )


def _curve(scored: Sequence[tuple[float, bool]]) -> list[tuple[float, _Result]]:
    n = right = 0
    curve: list[tuple[float, _Result]] = []
    for score, tied in groupby(scored, key=lambda item: item[0]):
        block = list(tied)
        n += len(block)
        right += sum(correct for _, correct in block)
        curve.append((score, _Result(n, right)))
    return curve


def _safe_curve(
    curve: Sequence[tuple[float, _Result]], total: _Result, minimum: int
) -> list[tuple[float, _Result]]:
    previous = _Result(0, 0)
    published: list[tuple[float, _Result]] = []
    for score, point in curve:
        right_delta = point.right - previous.right
        wrong_delta = point.n - previous.n - right_delta
        right_left = total.right - point.right
        wrong_left = total.n - point.n - right_left
        if all(
            is_publishable(n, minimum) for n in (right_delta, wrong_delta, right_left, wrong_left)
        ):
            published.append((score, point))
            previous = point
    return published


def _targets(
    selected: Sequence[tuple[float, bool]] | None,
    confirmation: Sequence[tuple[float, bool]] | None,
    minimum: int,
) -> dict[str, object]:
    if selected is None or confirmation is None:
        return {"status": "unavailable"}
    if not selected or not confirmation:
        return {"status": "undefined"}
    curve = _curve(selected)
    coverage_cuts = {
        target: next(
            (item for item in curve if item[1].n * _TARGET_SCALE >= target * len(selected)), None
        )
        for target in _COVERAGE_TARGETS
    }
    accuracy_cuts = {
        target: next(
            (
                item
                for item in reversed(curve)
                if item[1].right * _TARGET_SCALE >= target * item[1].n
            ),
            None,
        )
        for target in _ACCURACY_TARGETS
    }
    choices = sorted(
        {
            choice
            for choice in (*coverage_cuts.values(), *accuracy_cuts.values())
            if choice is not None
        },
        key=lambda item: item[0],
        reverse=True,
    )
    selection_safe = dict(_safe_curve(choices, curve[-1][1], minimum))
    confirmation_points: list[tuple[float, _Result]] = []
    for score in selection_safe:
        kept = [right for value, right in confirmation if value >= score]
        confirmation_points.append((score, _Result(len(kept), sum(kept))))
    confirmation_total = _Result(len(confirmation), sum(right for _, right in confirmation))
    confirmation_safe = dict(_safe_curve(confirmation_points, confirmation_total, minimum))

    def evaluate(choice: tuple[float, _Result] | None) -> dict[str, object]:
        if choice is None:
            return {"status": "unattainable"}
        score, fit = choice
        if score not in confirmation_safe:
            return {"status": "suppressed"}
        result = confirmation_safe[score]
        return {
            "status": "observed" if result.n else "undefined",
            "selection": fit.publish(len(selected), minimum),
            "confirmation": result.publish(len(confirmation), minimum),
        }

    return {
        "status": "exploratory",
        "selection_months": _FIRST_WINDOWS,
        "confirmation_months": _TOTAL_WINDOWS - _FIRST_WINDOWS,
        "coverage_targets": [
            {"target": target / _TARGET_SCALE, **evaluate(choice)}
            for target, choice in coverage_cuts.items()
        ],
        "accuracy_targets": [
            {"target": target / _TARGET_SCALE, **evaluate(choice)}
            for target, choice in accuracy_cuts.items()
        ],
    }


def coverage(windows: Sequence[DiagnosticInputs], *, min_group: int) -> dict[str, object]:
    """Compare saved filing and score-based retrospective curves for both arms."""
    rows = [row for window in windows for row in window.evaluation]
    report: dict[str, object] = {
        "tuning_scores": "unavailable",
        "curve_kind": "descriptive_test_scores",
        "intervals": "wilson_95_binomial_row_summary",
    }
    for arm in _ARMS:
        scored = _scored(rows, arm)
        curve = _curve(scored) if scored is not None else None
        if curve:
            curve = _safe_curve(curve, curve[-1][1], min_group)
        targets: dict[str, object] = {"status": "requires_eight_windows"}
        if len(windows) == _TOTAL_WINDOWS:
            earlier = [row for window in windows[:_FIRST_WINDOWS] for row in window.evaluation]
            later = [row for window in windows[_FIRST_WINDOWS:] for row in window.evaluation]
            targets = _targets(_scored(earlier, arm), _scored(later, arm), min_group)
        report[arm] = {
            "recorded": _recorded(rows, arm).publish(len(rows), min_group),
            "curve": None
            if curve is None
            else [point.publish(len(rows), min_group) for _, point in curve],
            "targets": targets,
        }
    return report
