"""Fixed historical merchant probes for monthly replay diagnostics."""

import re
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from difflib import SequenceMatcher
from typing import Literal

from subledger.replay.diagnostic_types import (
    DiagnosticInputs,
    DiagnosticSection,
    EvaluationRow,
    is_publishable,
    safe_count,
)

type Mode = Literal["exact", "normalized", "fuzzy"]
_MODES: tuple[Mode, ...] = ("exact", "normalized", "fuzzy")
_OUTCOMES = ("unsupported", "ambiguous", "correct", "wrong")
_FUZZY_MINIMUM = 0.86
_FUZZY_MARGIN = 0.03
_TOKEN = re.compile(r"[^\W_]+")
_SUFFIX = re.compile(r"(?:\s+|^)\S*\d\S*$")


def _normalized(text: str) -> str:
    """Fold case and punctuation, and remove trailing tokens containing digits."""
    value = unicodedata.normalize("NFKC", text).casefold().strip()
    while (stripped := _SUFFIX.sub("", value).rstrip()) != value:
        value = stripped
    return " ".join(_TOKEN.findall(value))


def _fuzzy(key: str, candidates: Sequence[str]) -> tuple[str, bool]:
    if not key:
        return "", False
    scores = sorted(
        (
            (SequenceMatcher(None, key, candidate, autojunk=False).ratio(), candidate)
            for candidate in candidates
        ),
        reverse=True,
    )
    if not scores or scores[0][0] < _FUZZY_MINIMUM:
        return "", False
    best, match = scores[0]
    return match, len(scores) > 1 and best - scores[1][0] < _FUZZY_MARGIN


class _Outcomes:
    def __init__(self) -> None:
        self.counts: dict[str, int] = dict.fromkeys(_OUTCOMES, 0)
        self.collisions = 0
        self.masks: dict[str, set[str]] = {
            f"{change}_{arm}": set()
            for change in ("rescue", "regression")
            for arm in ("original", "reranked")
        }

    def add(self, row: EvaluationRow, matches: dict[str, set[int]], *, near_tie: bool) -> None:
        categories = {category for labels in matches.values() for category in labels}
        self.collisions += len(matches) > 1
        if not categories:
            self.counts["unsupported"] += 1
            return
        if near_tie or len(categories) != 1:
            self.counts["ambiguous"] += 1
            return
        correct = row.reference in categories
        self.counts["correct" if correct else "wrong"] += 1
        for arm, before in (("original", row.original), ("reranked", row.reranked)):
            if correct != (before == row.reference):
                change = "rescue" if correct else "regression"
                self.masks[f"{change}_{arm}"].add(row.row_id)

    def publish(self, minimum: int, margins: Mapping[str, int]) -> dict[str, int | None]:
        total = sum(self.counts.values())
        supported = total - self.counts["unsupported"]
        proposed = self.counts["correct"] + self.counts["wrong"]
        # Publish individual partition cells together so their complements cannot expose a
        # suppressed cell. Support has its own binary denominator.
        safe_partition = all(is_publishable(count, minimum) for count in self.counts.values())
        replacements: dict[str, int | None] = {}
        for name, ids in self.masks.items():
            change, arm = name.split("_", 1)
            cohort = "correct" if change == "rescue" else "wrong"
            numerator = len(ids)
            replacements[f"{change}s_{arm}"] = (
                safe_count(numerator, self.counts[cohort], minimum)
                if safe_partition and safe_count(numerator, margins[name], minimum) is not None
                else None
            )
        return {
            "supported": safe_count(supported, total, minimum),
            "collisions": safe_count(self.collisions, supported, minimum),
            "ambiguous": self.counts["ambiguous"] if safe_partition else None,
            "proposed": proposed if safe_partition else None,
            "correct": self.counts["correct"] if safe_partition else None,
            "wrong": self.counts["wrong"] if safe_partition else None,
            **replacements,
        }


def merchant_diagnostics(
    windows: Sequence[DiagnosticInputs], *, min_group: int
) -> DiagnosticSection:
    """Compare the three historical probes on all model-routed rows."""
    outcomes = {mode: _Outcomes() for mode in _MODES}
    margins: Counter[str] = Counter()
    for window in windows:
        exact: defaultdict[str, set[int]] = defaultdict(set)
        normalized: defaultdict[str, dict[str, set[int]]] = defaultdict(dict)
        for history in window.history:
            raw = history.merchant or history.text
            key = _normalized(raw)
            if raw.strip():
                exact[raw].add(history.category)
            if key:
                normalized[key].setdefault(raw, set()).add(history.category)
        candidates = tuple(sorted(normalized))
        matched_fuzzy: dict[str, tuple[str, bool]] = {}
        for row in window.evaluation:
            if not row.model_routed:
                continue
            for arm, category in (("original", row.original), ("reranked", row.reranked)):
                change = "regression" if category == row.reference else "rescue"
                margins[f"{change}_{arm}"] += 1
            raw = row.merchant or row.text
            key = _normalized(raw)
            exact_labels = exact.get(raw)
            outcomes["exact"].add(row, {raw: exact_labels} if exact_labels else {}, near_tie=False)
            outcomes["normalized"].add(row, normalized.get(key, {}), near_tie=False)
            if key not in matched_fuzzy:
                matched_fuzzy[key] = (key, False) if key in normalized else _fuzzy(key, candidates)
            match, near_tie = matched_fuzzy[key]
            outcomes["fuzzy"].add(row, normalized.get(match, {}), near_tie=near_tie)
    return DiagnosticSection(
        {mode: outcome.publish(min_group, margins) for mode, outcome in outcomes.items()},
        {
            f"{mode}_{name}": frozenset(ids)
            for mode, outcome in outcomes.items()
            for name, ids in outcome.masks.items()
        },
    )
