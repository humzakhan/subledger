"""Descriptive replay filing curves with joint disclosure control across arms."""

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from itertools import groupby
from math import sqrt
from typing import Literal

from subledger.replay.diagnostic_types import DiagnosticInputs, EvaluationRow

type Arm = Literal["original", "reranked"]
type RowSet = frozenset[str]
type Admit = Callable[..., bool]  # a further disclosure check of row sets
_COVERAGE_TARGETS = (600, 700, 800, 900, 950, 990, 996)
_ACCURACY_TARGETS = (985, 990, 995, 996)
_FIRST_WINDOWS = 5
_TOTAL_WINDOWS = 8
_TARGET_SCALE = 1000


@dataclass(frozen=True, slots=True)
class _Filing:
    filed: RowSet
    right: RowSet

    def publish(self, total: int, *, include_accuracy: bool) -> dict[str, object]:
        count, correct = len(self.filed), len(self.right)
        accuracy = include_accuracy and count > 0
        return {
            "n_filed": count,
            "coverage": count / total if total else None,
            "n_correct": correct if accuracy else None,
            "n_errors": count - correct if accuracy else None,
            "accuracy": correct / count if accuracy else None,
            "reviews_per_500": 500 * (total - count) / total if total else None,
            "wilson_95": _wilson(correct, count) if accuracy else None,
        }


class _Publication:
    """The cumulative partition induced by filed, correct and cohort totals."""

    def __init__(self, universe: RowSet, minimum: int, also: Admit | None = None) -> None:
        self.parts = (universe,)
        self.minimum = minimum
        self.also = also

    def admit(self, *groups: RowSet) -> bool:
        """Keep a new release only if every nonempty membership atom remains large."""
        parts = self.parts
        for group in groups:
            parts = tuple(
                piece for part in parts if part for piece in (part & group, part - group) if piece
            )
            if any(len(piece) < self.minimum for piece in parts):
                return False
        if self.also is not None and not self.also(*groups):
            return False
        self.parts = parts
        return True


def _wilson(right: int, total: int) -> tuple[float, float]:
    z = 1.959963984540054
    p = right / total
    denominator = 1 + z**2 / total
    midpoint = (p + z**2 / (2 * total)) / denominator
    half = z * sqrt((p * (1 - p) + z**2 / (4 * total)) / total) / denominator
    return max(0.0, midpoint - half), min(1.0, midpoint + half)


def _correct(row: EvaluationRow, arm: Arm) -> bool:
    return row.reference == (row.original if arm == "original" else row.reranked)


def _from_rows(rows: Iterable[EvaluationRow], arm: Arm) -> _Filing:
    found = tuple(rows)
    return _Filing(
        frozenset(row.row_id for row in found),
        frozenset(row.row_id for row in found if _correct(row, arm)),
    )


def _recorded(rows: Sequence[EvaluationRow], arm: Arm, publication: _Publication) -> object:
    point = _from_rows(
        (row for row in rows if (row.original_filed if arm == "original" else row.reranked_filed)),
        arm,
    )
    if publication.admit(point.filed, point.right):
        return point.publish(len(rows), include_accuracy=True)
    if publication.admit(point.filed):
        return point.publish(len(rows), include_accuracy=False)
    return None


def _scored(rows: Sequence[EvaluationRow], arm: Arm) -> list[tuple[float, EvaluationRow]] | None:
    found: list[tuple[float, EvaluationRow]] = []
    for row in rows:
        score = row.original_score if arm == "original" else row.reranked_score
        if score is None:
            return None
        found.append((score, row))
    return sorted(found, key=lambda item: item[0], reverse=True)


def _curve(scored: Sequence[tuple[float, EvaluationRow]], arm: Arm) -> list[tuple[float, _Filing]]:
    filed: set[str] = set()
    right: set[str] = set()
    curve: list[tuple[float, _Filing]] = []
    for score, group in groupby(scored, key=lambda item: item[0]):
        for _, row in group:
            filed.add(row.row_id)
            if _correct(row, arm):
                right.add(row.row_id)
        curve.append((score, _Filing(frozenset(filed), frozenset(right))))
    return curve


def _fixed(
    scored: Sequence[tuple[float, EvaluationRow]], arm: Arm, cutoffs: Sequence[float]
) -> list[tuple[float, _Filing]]:
    return [
        (cutoff, _from_rows((row for score, row in scored if score >= cutoff), arm))
        for cutoff in cutoffs
    ]


def _targets(
    windows: Sequence[DiagnosticInputs], arm: Arm, publication: _Publication
) -> dict[str, object]:
    if len(windows) != _TOTAL_WINDOWS:
        return {"status": "requires_eight_windows"}
    early = [row for window in windows[:_FIRST_WINDOWS] for row in window.evaluation]
    later = [row for window in windows[_FIRST_WINDOWS:] for row in window.evaluation]
    selected, confirmation = _scored(early, arm), _scored(later, arm)
    if selected is None or confirmation is None:
        return {"status": "unavailable"}
    if not selected or not confirmation:
        return {"status": "undefined"}
    curve = _curve(selected, arm)
    selection_ids = frozenset(row.row_id for row in early)
    decisions: dict[float, dict[str, object]] = {}

    def evaluate(choice: tuple[float, _Filing] | None) -> dict[str, object]:
        if choice is None:
            return {"status": "unattainable"}
        score, fit = choice
        if score in decisions:
            return decisions[score]
        final = _from_rows((row for value, row in confirmation if value >= score), arm)
        result: dict[str, object]
        if publication.admit(selection_ids, fit.filed, fit.right, final.filed, final.right):
            result = {
                "status": "observed" if final.filed else "undefined",
                "selection": fit.publish(len(selected), include_accuracy=True),
                "confirmation": final.publish(len(confirmation), include_accuracy=True),
            }
        else:
            result = {"status": "suppressed"}
        decisions[score] = result
        return result

    return {
        "status": "exploratory",
        "selection_months": _FIRST_WINDOWS,
        "confirmation_months": _TOTAL_WINDOWS - _FIRST_WINDOWS,
        "coverage_targets": [
            {
                "target": target / _TARGET_SCALE,
                **evaluate(
                    next(
                        (
                            item
                            for item in curve
                            if len(item[1].filed) * _TARGET_SCALE >= target * len(early)
                        ),
                        None,
                    )
                ),
            }
            for target in _COVERAGE_TARGETS
        ],
        "accuracy_targets": [
            {
                "target": target / _TARGET_SCALE,
                **evaluate(
                    next(
                        (
                            item
                            for item in reversed(curve)
                            if len(item[1].right) * _TARGET_SCALE >= target * len(item[1].filed)
                        ),
                        None,
                    )
                ),
            }
            for target in _ACCURACY_TARGETS
        ],
    }


def coverage(
    windows: Sequence[DiagnosticInputs],
    *,
    min_group: int,
    include_reranked: bool = True,
    admit: Admit | None = None,
    cutoffs: Sequence[float] | None = None,
) -> dict[str, object]:
    """Release original filing first, then secondary points when jointly publishable.

    `admit` adds a check against releases outside this report. With fixed `cutoffs` there are
    no cutoff targets, and both recorded points precede the curves, the reranked curve first.
    """
    rows = [row for window in windows for row in window.evaluation]
    publication = _Publication(frozenset(row.row_id for row in rows), min_group, admit)
    report: dict[str, object] = {
        "tuning_scores": "unavailable",
        "curve_kind": "descriptive_test_scores",
        "intervals": "wilson_95_binomial_row_summary",
    }
    arms: tuple[Arm, ...] = ("original", "reranked") if include_reranked else ("original",)
    # Fixed cutoffs: both recorded points come before either curve can narrow what is safe.
    early = {} if cutoffs is None else {arm: _recorded(rows, arm, publication) for arm in arms}
    for arm in arms if cutoffs is None else arms[::-1]:
        recorded = early[arm] if arm in early else _recorded(rows, arm, publication)
        chosen = {"targets": _targets(windows, arm, publication)} if cutoffs is None else {}
        scored = _scored(rows, arm)
        report[arm] = {
            "recorded": recorded,
            **chosen,
            "curve": None
            if scored is None
            else [
                ({} if cutoffs is None else {"cutoff": score})
                | point.publish(len(rows), include_accuracy=True)
                for score, point in (
                    _curve(scored, arm) if cutoffs is None else _fixed(scored, arm, cutoffs)
                )
                if publication.admit(point.filed, point.right)
            ],
        }
    return report
