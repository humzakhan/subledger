"""In-memory replay evidence and the selection-only release of aggregates."""

import math
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Literal

from subledger.backends.prediction_evidence import PredictionEvidence
from subledger.replay.diagnostic_disclosure import Disclosure, Group

__all__ = [
    "CapturedReplayEvidence",
    "DiagnosticRow",
    "ReplayEvidenceCapture",
    "SelectionDiagnostic",
    "WindowPredictionEvidence",
    "diagnose_selection",
]

_MINIMUM = 5
_BINS = 4
_BANDS = 10


@dataclass(frozen=True, slots=True)
class WindowPredictionEvidence:
    """Aligned to dev row-ID order for tune and prediction input order for test."""

    tune: tuple[PredictionEvidence | None, ...]
    test: tuple[PredictionEvidence | None, ...]


@dataclass(frozen=True, slots=True)
class SelectionDiagnostic:
    """Pooled deferred right/wrong counts and lower AUC bands (signal, confidence)."""

    deferred: tuple[int, int] | None
    auc_bands: dict[str, tuple[float, float] | None]
    disclosure_limited: bool


@dataclass(frozen=True, slots=True)
class CapturedReplayEvidence:
    """Only assigned to the caller's capture after the replay finishes."""

    windows: tuple[tuple[str, WindowPredictionEvidence], ...] = field(repr=False)
    diagnostic: SelectionDiagnostic
    scorer_code_hash: str
    isolation_tier: Literal["T1"] = "T1"


@dataclass(slots=True)
class ReplayEvidenceCapture:
    """Local Python opt-in. Entry indices are one-based, as in the replay report."""

    entry_index: int
    result: CapturedReplayEvidence | None = field(init=False, default=None, repr=False)


@dataclass(frozen=True, slots=True)
class DiagnosticRow:
    """Selection test outcome. Correctness is separate from prediction evidence."""

    filed: bool
    correct: bool
    evidence: PredictionEvidence | None


def _unit_bin(value: float | None) -> int | None:
    if value is None or not math.isfinite(value):
        return None
    return min(_BINS - 1, int(max(0.0, min(1.0, value)) * _BINS))


def _yes_bin(log_yes: float | None) -> int | None:
    if log_yes is None or not math.isfinite(log_yes):
        return None
    return _unit_bin(math.exp(min(0.0, log_yes)))


def _similarity_bin(similarity: float | None) -> int | None:
    return _unit_bin(None if similarity is None else (similarity + 1.0) / 2.0)


def _support_bin(support: int | None) -> int | None:
    bounds = (1, 5, 10)
    return None if support is None else sum(support >= bound for bound in bounds)


type _Binner = Callable[[PredictionEvidence], int | None]
_SIGNALS: tuple[tuple[str, _Binner], ...] = (
    ("head_top_probability", lambda e: _unit_bin(e.head_top_probability)),
    ("head_top_gap", lambda e: _unit_bin(e.head_top_gap)),
    ("chosen_head_probability", lambda e: _unit_bin(e.chosen_head_probability)),
    ("chosen_log_yes", lambda e: _yes_bin(e.chosen_log_yes)),
    ("head_agrees", lambda e: _unit_bin(e.head_agrees)),
    ("final_margin", lambda e: _unit_bin(e.final_margin)),
    ("nearest_train_similarity", lambda e: _similarity_bin(e.nearest_train_similarity)),
    ("neighbour_agreement", lambda e: _unit_bin(e.neighbour_agreement)),
    ("train_support", lambda e: _support_bin(e.train_support)),
)

type _LocalMonth = tuple[Sequence[DiagnosticRow], Sequence[Group]]
type _ModelRow = tuple[int, bool, PredictionEvidence]
type _Histogram = dict[tuple[int, bool], set[int]]


def _small(groups: Sequence[Group]) -> bool:
    return any(0 < len(group) < _MINIMUM for group in groups)


def _histogram(rows: Sequence[_ModelRow], binner: _Binner) -> _Histogram | None:
    groups: defaultdict[tuple[int, bool], set[int]] = defaultdict(set)
    for position, correct, evidence in rows:
        value = binner(evidence)
        if value is None:
            return None
        groups[value, correct].add(position)
    return groups


def _pairs(histogram: _Histogram) -> tuple[int, int]:
    """Return twice the wins and twice the pair count, so tied pairs count as half."""
    goods = [(value, len(rows)) for (value, correct), rows in histogram.items() if correct]
    bads = [(value, len(rows)) for (value, correct), rows in histogram.items() if not correct]
    wins = sum(
        good_n * bad_n * (int(good >= bad) + int(good > bad))
        for good, good_n in goods
        for bad, bad_n in bads
    )
    return wins, 2 * sum(n for _, n in goods) * sum(n for _, n in bads)


def _auc_band(wins: int, pairs: int) -> float:
    return (wins * _BANDS // pairs) / _BANDS


def _comparison(
    model_months: Sequence[Sequence[_ModelRow]], binner: _Binner, disclosure: Disclosure
) -> tuple[float, float] | None:
    groups: list[Group] = []
    signal_wins = confidence_wins = pair_count = 0
    for rows in model_months:
        signal = _histogram(rows, binner)
        confidence = _histogram(rows, lambda e: _unit_bin(e.final_confidence))
        if signal is None or confidence is None:
            return None
        groups.extend(frozenset(group) for hist in (signal, confidence) for group in hist.values())
        signal_n, pairs = _pairs(signal)
        confidence_n, _ = _pairs(confidence)
        signal_wins += signal_n
        confidence_wins += confidence_n
        pair_count += pairs
    if not pair_count or _small(groups) or not disclosure.admit(*groups):
        return None
    return _auc_band(signal_wins, pair_count), _auc_band(confidence_wins, pair_count)


def diagnose_selection(months: Sequence[_LocalMonth]) -> SelectionDiagnostic:
    """Pool only selection test months. Known report groups use month-local positions."""
    known: list[Group] = []
    statuses: defaultdict[tuple[bool, bool], set[int]] = defaultdict(set)
    model_months: list[list[_ModelRow]] = []
    offset = 0
    for rows, public in months:
        known.extend(frozenset(offset + position for position in group) for group in public)
        model: list[_ModelRow] = []
        for position, row in enumerate(rows, start=offset):
            statuses[row.filed, row.correct].add(position)
            if not row.filed and row.evidence is not None:
                model.append((position, row.correct, row.evidence))
        model_months.append(model)
        offset += len(rows)

    disclosure = Disclosure(offset, (known,))
    deferred = None
    right, wrong = (frozenset(statuses[False, correct]) for correct in (True, False))
    if not _small([frozenset(rows) for rows in statuses.values()]) and disclosure.admit(
        right, wrong
    ):
        deferred = (len(right), len(wrong))
    auc_bands = {name: _comparison(model_months, binner, disclosure) for name, binner in _SIGNALS}
    return SelectionDiagnostic(deferred, auc_bands, disclosure.too_large)
