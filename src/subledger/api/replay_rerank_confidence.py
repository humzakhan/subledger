"""The history, fit and status of one replay entry with an evidence confidence (SPEC-016 1.19)."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from subledger.api.replay_rerank import RerankPrediction
from subledger.backends.prediction_evidence import PredictionEvidence
from subledger.backends.rerank_confidence import EvidenceExample, fit_evidence
from subledger.core import ErrorCode, SubledgerError, atomic_write_text
from subledger.replay import Window
from subledger.replay.confidence import history_months

__all__ = ["Calibrate", "EvidenceConfidence", "Scorer", "evidence_examples"]

_MIN_HISTORY = 2
_STATUSES = ("fitted", "fallback")

# One confidence for each model-routed row, or None when a row lacks a feature.
type Scorer = Callable[[Sequence[PredictionEvidence]], list[float] | None]
# Takes the tune rows alone and freezes the choice: the fitted scorer, or None for section 1.15.
type Calibrate = Callable[[Sequence[PredictionEvidence]], Scorer | None]


def evidence_examples(
    results: Sequence[RerankPrediction],
    signals: Sequence[PredictionEvidence | None],
    truths: Sequence[str],
) -> list[EvidenceExample]:
    """The signals and outcome of each model-routed row. A row without its signals refuses."""
    if len(results) != len(signals) or any(
        (result.answer is None) != (signal is None)
        for result, signal in zip(results, signals, strict=False)
    ):
        raise SubledgerError(ErrorCode.E_CHECK_FAILED, "The replay evidence does not align.")
    return [
        (signal, result.label == truth)
        for result, signal, truth in zip(results, signals, truths, strict=True)
        if signal is not None
    ]


@dataclass(slots=True)
class EvidenceConfidence:
    """`answered` holds the signals of one process only. Only the status words reach disk."""

    past: Mapping[str, Window]  # every eligible history month of the data
    tune_months: int
    answered: dict[str, list[EvidenceExample]] = field(
        default_factory=dict[str, list[EvidenceExample]]
    )
    finished: dict[str, str] = field(default_factory=dict[str, str])  # month -> status
    _latest: dict[str, str] = field(default_factory=dict[str, str])

    def calibrator(
        self, month: str, answer: Callable[[Window], list[EvidenceExample]]
    ) -> Calibrate:
        """Fit on the history of `month`, answering each month that has no result yet."""
        needed = [
            self.past[name] for name in history_months(month, self.tune_months) if name in self.past
        ]
        fit = None
        if len(needed) >= _MIN_HISTORY:
            for window in needed:
                if window.month not in self.answered:
                    self.answered[window.month] = answer(window)
            fit = fit_evidence([self.answered[window.month] for window in needed])

        def calibrate(tune: Sequence[PredictionEvidence]) -> Scorer | None:
            scorer = None if fit is None or fit.scores(tune) is None else fit.scores
            self._latest[month] = "fallback" if scorer is None else "fitted"
            return scorer

        return calibrate

    def save(self, path: Path, month: str) -> None:
        """Write the status before the window's checkpoint, so that a resume finds it."""
        atomic_write_text(path, self._latest[month])

    def restore(self, path: Path, month: str) -> None:
        status = path.read_text(encoding="utf-8") if path.is_file() else ""
        if status not in _STATUSES:
            raise SubledgerError(ErrorCode.E_CHECK_FAILED, "A finished window has no status.")
        self._latest[month] = status

    def finish(self, month: str) -> None:
        """List the window, once its checkpoint is written or read back."""
        self.finished[month] = self._latest[month]
