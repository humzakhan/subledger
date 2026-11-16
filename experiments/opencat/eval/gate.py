"""Fit on calibration only; application cannot fit or update a threshold."""
import math
from dataclasses import dataclass
from typing import Sequence
from scipy.stats import beta


@dataclass(frozen=True)
class FrozenThreshold:
    threshold: float
    coverage: float
    target_precision: float
    calibration_set_sha: str
    fitted_on: str = 'calibration'


def _rows(p_correct: Sequence[float | None], correct: Sequence[bool]) -> list[tuple[float, bool]]:
    if len(p_correct) != len(correct):
        raise ValueError('Mismatched gate inputs')
    rows = []
    for p, y in zip(p_correct, correct):
        if type(y) is not bool or (p is not None and (not math.isfinite(p) or not 0 <= p <= 1)):
            raise ValueError('Invalid gate inputs')
        if p is not None:
            rows.append((p, y))
    return rows


def fit_threshold(p_correct: Sequence[float | None], correct: Sequence[bool],
                  target_precision: float = 0.95, *, calibration_set_sha: str) -> FrozenThreshold:
    if not 0 < target_precision <= 1 or not calibration_set_sha:
        raise ValueError('Calibration provenance and valid target required')
    rows = _rows(p_correct, correct)
    count = successes = 0
    best = 1.0000000000000002  # finite sentinel above all valid probabilities
    coverage = 0.0
    grouped: dict[float, list[bool]] = {}
    for p, y in rows:
        grouped.setdefault(p, []).append(y)
    for p in sorted(grouped, reverse=True):
        count += len(grouped[p])
        successes += sum(grouped[p])
        if successes / count >= target_precision:
            best, coverage = p, count / len(correct)
    return FrozenThreshold(best, coverage, target_precision, calibration_set_sha)


def apply_threshold(p_correct: Sequence[float | None], correct: Sequence[bool],
                    frozen: FrozenThreshold, *, evaluation_set_sha: str) -> dict[str, float | int | None]:
    if frozen.fitted_on != 'calibration' or evaluation_set_sha == frozen.calibration_set_sha:
        raise ValueError('Apply requires a separate evaluation set and frozen calibration threshold')
    if not math.isfinite(frozen.threshold) or not 0 <= frozen.threshold <= 1.0000000000000002:
        raise ValueError('Invalid frozen threshold')
    silent = [y for p, y in _rows(p_correct, correct) if p >= frozen.threshold]
    n, successes = len(silent), sum(silent)
    return {'silent_coverage': n / len(correct) if correct else None,
            'silent_precision': successes / n if n else None, 'silent_n': n,
            'precision_cp95_lower': float(beta.ppf(0.05, successes, n - successes + 1)) if successes else 0.0}
