"""Classify metrics, intervals and automation counts (SPEC-007 section 1.2).

Every proportion is computed from exact integer counts and turned into a float once.
"""

import json
import math
import random
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from typing import Final, Literal

from subledger.backends.base import verify_manifest
from subledger.backends.predictions import DEV_PREDICTIONS_FILE, read_dev_predictions
from subledger.backends.threshold import decide, load_decision
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.scoring.models import Automation, Delta, DevMetrics, Increment, Metric, RungRow

__all__ = [
    "Scored",
    "bootstrap_seed",
    "count_unscored_classes",
    "dev_metrics",
    "increment",
    "paired_delta",
    "proportion",
    "score_rung",
    "wilson",
    "with_macro_intervals",
]

_Z: Final = 1.959964
_RESAMPLES: Final = 1000
# Nearest-rank 2.5th and 97.5th percentiles of 1,000 sorted resamples.
_LOW_INDEX: Final = 24
_HIGH_INDEX: Final = 974


@dataclass(frozen=True, slots=True)
class Scored:
    """One rung's predictions on the rows, in row order, and which rows it accepts."""

    rung: str
    threshold: float | None
    predicted: list[str | None]
    accepted: list[bool]

    @classmethod
    def at_threshold(
        cls,
        rung: str,
        predicted: list[str | None],
        confidences: Sequence[float | None],
        threshold: float | None,
    ) -> "Scored":
        """Accept rows with `decide`, the function `predict run` uses (REQ-007-37)."""
        accepted = [c is not None and decide(c, threshold) for c in confidences]
        return cls(rung, threshold, predicted, accepted)


def wilson(num: int, den: int) -> tuple[float, float]:
    """Return the 95% Wilson interval of `num/den`; (0.0, 1.0) when `den` is 0."""
    if den == 0:
        return 0.0, 1.0
    p = num / den
    z2 = _Z * _Z
    centre = p + z2 / (2 * den)
    half = _Z * math.sqrt(p * (1 - p) / den + z2 / (4 * den * den))
    scale = 1 + z2 / den
    lower = 0.0 if num == 0 else max(0.0, min(p, (centre - half) / scale))
    upper = 1.0 if num == den else min(1.0, max(p, (centre + half) / scale))
    return lower, upper


def proportion(num: int, den: int) -> Metric:
    """Return `num/den` with its Wilson interval."""
    lower, upper = wilson(num, den)
    value = float(Fraction(num, den)) if den else 0.0
    return Metric(num=num, den=den, value=value, lower=lower, upper=upper, interval="wilson")


def _class_vector(truth: str, predicted: str | None, labels: Sequence[str]) -> list[int]:
    """Return `[tp, fp, fn]` per label for one row. A value outside `labels` is only a miss."""
    vector: list[int] = []
    for label in labels:
        is_truth, is_predicted = truth == label, predicted == label
        vector += [
            int(is_truth and is_predicted),
            int(is_predicted and not is_truth),
            int(is_truth and not is_predicted),
        ]
    return vector


def _macro_f1(totals: Sequence[int]) -> Fraction:
    """Return the mean F1 over the classes with support above zero."""
    scores = [
        Fraction(2 * tp, 2 * tp + fp + fn)
        for tp, fp, fn in zip(totals[0::3], totals[1::3], totals[2::3], strict=True)
        if tp + fn > 0
    ]
    return sum(scores, Fraction(0)) / len(scores) if scores else Fraction(0)


def count_unscored_classes(truths: Sequence[str], labels: Sequence[str]) -> int:
    """Count the labels with no true row. A count, never names."""
    return len(set(labels) - set(truths))


def score_rung(truths: Sequence[str], scored: Scored, labels: Sequence[str]) -> RungRow:
    """Score one rung. `macro_f1` has no interval until `with_macro_intervals` adds it."""
    n = len(truths)
    correct = [p == t for p, t in zip(scored.predicted, truths, strict=True)]
    accepted = scored.accepted
    n_accepted = sum(accepted)
    errors = sum(a and not c for a, c in zip(accepted, correct, strict=True))
    totals = [0] * (3 * len(labels))
    for truth, predicted in zip(truths, scored.predicted, strict=True):
        totals = [
            a + b for a, b in zip(totals, _class_vector(truth, predicted, labels), strict=True)
        ]
    macro = _macro_f1(totals)
    per_100 = Fraction(100, n) if n else Fraction(0)
    return RungRow(
        rung=scored.rung,
        metrics={
            "accuracy": proportion(sum(correct), n),
            "macro_f1": Metric(
                num=macro.numerator,
                den=macro.denominator,
                value=float(macro),
                lower=None,
                upper=None,
                interval="unit_bootstrap",
            ),
            "accuracy_at_coverage": proportion(n_accepted - errors, n_accepted),
        },
        automation=Automation(
            threshold=scored.threshold,
            n=n,
            n_accepted=n_accepted,
            n_review=n - n_accepted,
            accepted_errors=errors,
            achieved_coverage=proportion(n_accepted, n),
            accepted_error_rate=proportion(errors, n_accepted),
            reviews_saved_per_100=float(per_100 * n_accepted),
            accepted_errors_per_100=float(per_100 * errors),
            reviews_per_100=float(per_100 * (n - n_accepted)),
        ),
    )


def bootstrap_seed(holdout_hash: str) -> int:
    """Return `int(sha256(holdout_hash)[:8], 16)`."""
    return int(sha256(holdout_hash.encode("utf-8")).hexdigest()[:8], 16)


def _resample_units(
    vectors: Sequence[Sequence[int]], units: Sequence[str], seed: int
) -> list[list[int]]:
    """Sum the row vectors per unit, then resample whole units with replacement."""
    by_unit: dict[str, list[int]] = {}
    for unit, vector in zip(units, vectors, strict=True):
        current = by_unit.get(unit)
        by_unit[unit] = (
            list(vector)
            if current is None
            else [a + b for a, b in zip(current, vector, strict=True)]
        )
    table = [by_unit[unit] for unit in sorted(by_unit)]
    columns = list(zip(*table, strict=True))
    rng = random.Random(seed)  # noqa: S311 - a reproducible bootstrap, not a secret
    population = range(len(table))
    sums: list[list[int]] = []
    for _ in range(_RESAMPLES):
        draw = rng.choices(population, k=len(table))
        sums.append([sum(map(column.__getitem__, draw)) for column in columns])
    return sums


def _percentiles(samples: list[float], value: float) -> tuple[float, float]:
    """Return the percentile interval, widened if needed so that it holds `value`."""
    ordered = sorted(samples)
    return min(ordered[_LOW_INDEX], value), max(ordered[_HIGH_INDEX], value)


def with_macro_intervals(  # noqa: PLR0913, PLR0917 - the rows, their data and the seed
    rows: Sequence[RungRow],
    truths: Sequence[str],
    predictions: Sequence[Sequence[str | None]],
    labels: Sequence[str],
    units: Sequence[str],
    seed: int,
) -> list[RungRow]:
    """Add the unit-bootstrap interval of `macro_f1` to each rung."""
    result: list[RungRow] = []
    for row, predicted in zip(rows, predictions, strict=True):
        vectors = [_class_vector(t, p, labels) for t, p in zip(truths, predicted, strict=True)]
        samples = [float(_macro_f1(totals)) for totals in _resample_units(vectors, units, seed)]
        macro = row.metrics["macro_f1"]
        lower, upper = _percentiles(samples, macro.value)
        with_bounds = macro.model_copy(update={"lower": lower, "upper": upper})
        result.append(row.model_copy(update={"metrics": row.metrics | {"macro_f1": with_bounds}}))
    return result


def paired_delta(
    vectors: Sequence[tuple[int, int]], units: Sequence[str], seed: int | None
) -> Delta:
    """Return `100 * sum(difference) / rows` with a paired interval. `vectors` hold `(1, diff)`."""
    value = float(Fraction(100 * sum(diff for _, diff in vectors), len(vectors) or 1))
    if seed is None or not vectors:
        return Delta(value=value, lower=None, upper=None)
    samples = [
        float(Fraction(100 * diff, rows)) for rows, diff in _resample_units(vectors, units, seed)
    ]
    lower, upper = _percentiles(samples, value)
    return Delta(value=value, lower=lower, upper=upper)


def increment(  # noqa: PLR0913 - the two rungs, the rows they share and the bootstrap settings
    truths: Sequence[str],
    candidate: Scored,
    lookup: Scored,
    units: Sequence[str],
    repeat: Sequence[bool],
    *,
    seed: int,
    min_units: int,
    versus: Literal["payee_lookup", "reference"] = "payee_lookup",
) -> Increment:
    """Return the candidate minus the payee lookup on the same rows (D16, REQ-007-38)."""
    sufficient = len(set(units)) >= min_units
    used = seed if sufficient else None
    saved = [(1, int(c) - int(b)) for c, b in zip(candidate.accepted, lookup.accepted, strict=True)]
    errors = [
        (1, int(ca and cp != t) - int(ba and bp != t))
        for t, ca, cp, ba, bp in zip(
            truths,
            candidate.accepted,
            candidate.predicted,
            lookup.accepted,
            lookup.predicted,
            strict=True,
        )
    ]
    groups = {
        "repeat": [i for i, seen in enumerate(repeat) if seen],
        "new": [i for i, seen in enumerate(repeat) if not seen],
    }
    enough = all(len({units[i] for i in rows}) >= min_units for rows in groups.values())
    by_novelty = None
    if sufficient and enough:
        by_novelty = {
            name: paired_delta([saved[i] for i in rows], [units[i] for i in rows], seed)
            for name, rows in groups.items()
        }
    return Increment.model_validate(
        {
            "versus": versus,
            "reviews_saved_per_100": paired_delta(saved, units, used),
            "accepted_errors_per_100": paired_delta(errors, units, used),
            "interval": "unit_bootstrap",
            "sufficient": sufficient,
            "by_novelty": by_novelty,
        }
    )


def dev_metrics(rung: str, artifact_dir: Path, dev_path: Path) -> DevMetrics:
    """Score `artifact_dir/dev_predictions.parquet` against `dev.parquet` (never the holdout).

    `label_field`, `labels` come from the manifest and the threshold from `decision.json`.
    `macro_f1` has no interval on dev.
    """
    import duckdb  # noqa: PLC0415 - heavy, loaded only when needed

    manifest = verify_manifest(artifact_dir)
    threshold = load_decision(artifact_dir).threshold
    with duckdb.connect() as db:
        rows = db.execute(
            "SELECT row_id, label_json FROM read_parquet(?) ORDER BY row_id", [str(dev_path)]
        ).fetchall()
    truth_by_id = {
        str(row_id): str(json.loads(str(label))[manifest.label_field]) for row_id, label in rows
    }
    predictions = read_dev_predictions(artifact_dir / DEV_PREDICTIONS_FILE)
    if sorted(p.row_id for p in predictions) != sorted(truth_by_id):
        raise SubledgerError(ErrorCode.E_VALIDATION, "Dev predictions and dev rows do not match.")
    truths = [truth_by_id[p.row_id] for p in predictions]
    scored = Scored.at_threshold(
        rung,
        [p.label for p in predictions],
        [p.confidence for p in predictions],
        threshold,
    )
    row = score_rung(truths, scored, manifest.labels)
    return DevMetrics(
        rung=rung,
        n_dev=len(truths),
        dev_correct=row.metrics["accuracy"].num,
        threshold=threshold,
        metrics=row.metrics,
        automation=row.automation,
    )
