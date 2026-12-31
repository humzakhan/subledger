"""Counts and descriptive curves for a saved monthly replay (SPEC-016 section 1.10)."""

from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Literal

from subledger.replay.diagnostic_types import (
    EvaluationRow,
    is_publishable,
    safe_count,
)

type Arm = Literal["original", "reranked"]
_ARMS: tuple[Arm, ...] = ("original", "reranked")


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
    universe: frozenset[str],
    masks: Mapping[str, frozenset[str]],
    *,
    min_group: int,
    margins: Sequence[frozenset[str]] = (),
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
        selected = universe.intersection(*(masks[name] for name in required))
        if any(
            safe_count(len(selected & group), len(group), min_group) is None for group in margins
        ):
            return None
        return safe_count(len(selected), len(universe), min_group)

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
