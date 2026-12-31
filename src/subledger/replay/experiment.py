"""Aligned, pooled category changes for the opt-in monthly replay experiment."""

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TypedDict

from subledger.replay.diagnostic_types import is_publishable
from subledger.replay.windows import Window

__all__ = ["PredictionPair", "compare_experiment"]

_MIN_GROUP = 5
type _Key = tuple[str, str]  # month, row ID
type _Predictions = Sequence[Mapping[str, object]]
type _Partition = tuple[frozenset[_Key], ...]


@dataclass(frozen=True, slots=True)
class PredictionPair:
    """Predictions of two entries at the same seed."""

    original: _Predictions
    variant: _Predictions


class _Confusion(TypedDict):
    truth: int
    prediction: int
    count: int


class _Comparison(TypedDict):
    entry_index: int
    corrected: int | None
    regressed: int | None
    unseen_corrected: int | None
    unseen_regressed: int | None
    removed_confusions: list[_Confusion]
    introduced_confusions: list[_Confusion]


class _Report(TypedDict):
    n_test_rows: int
    unseen_rows: int | None
    unseen_categories: int | None
    comparisons: list[_Comparison]


class _Disclosure:
    """Keep positive published intersections and remainders at the minimum size."""

    def __init__(self, keys: set[_Key], margins: Sequence[_Partition]) -> None:
        # Each arm has exact correct and incorrect totals per month at its seed.
        # Refine those known groups with every release, as well as the pooled population.
        self._partitions = [[keys], *([set(group) for group in partition] for partition in margins)]

    def count(self, keys: set[_Key]) -> int | None:
        if not is_publishable(len(keys), _MIN_GROUP):
            return None
        refined: list[list[set[_Key]]] = []
        for partition in self._partitions:
            split: list[set[_Key]] = []
            for group in partition:
                inside, outside = group & keys, group - keys
                if inside and outside and min(len(inside), len(outside)) < _MIN_GROUP:
                    return None
                split.extend(part for part in (inside, outside) if part)
            refined.append(split)
        self._partitions = refined
        return len(keys)

    def paired_counts(self, first: set[_Key], second: set[_Key]) -> tuple[int | None, int | None]:
        """Release both transition counts together when the public margins link them."""
        previous = self._partitions
        left, right = self.count(first), self.count(second)
        if left is None or right is None:
            self._partitions = previous
            return None, None
        return left, right


def _aligned(
    rows: _Predictions, expected: set[_Key], categories: Mapping[str, int]
) -> dict[_Key, int] | None:
    found: dict[_Key, int] = {}
    for row in rows:
        key = (str(row["month"]), str(row["row_id"]))
        label = str(row["label"])
        if key in found or label not in categories:
            return None
        found[key] = categories[label]
    return found if found.keys() == expected else None


def _confusions(
    cells: Mapping[tuple[int, int], set[_Key]], disclosure: _Disclosure
) -> list[_Confusion]:
    found: list[_Confusion] = []
    for (truth, prediction), keys in sorted(cells.items()):
        count = disclosure.count(keys)
        if count is not None:
            found.append({"truth": truth, "prediction": prediction, "count": count})
    return found


def _hidden(index: int) -> _Comparison:
    return {
        "entry_index": index,
        "corrected": None,
        "regressed": None,
        "unseen_corrected": None,
        "unseen_regressed": None,
        "removed_confusions": [],
        "introduced_confusions": [],
    }


def _compare(  # noqa: PLR0913, PLR0917 - compare and disclose one matched pair
    index: int,
    truths: Mapping[_Key, int],
    before: Mapping[_Key, int],
    after: Mapping[_Key, int],
    disclosure: _Disclosure,
    unseen: set[_Key] | None,
) -> _Comparison:
    removed: defaultdict[tuple[int, int], set[_Key]] = defaultdict(set)
    added: defaultdict[tuple[int, int], set[_Key]] = defaultdict(set)
    fixed: set[_Key] = set()
    broken: set[_Key] = set()
    for key, truth in truths.items():
        old, new = before[key], after[key]
        if old == new:
            continue
        if old != truth:
            removed[truth, old].add(key)
        if new != truth:
            added[truth, new].add(key)
        if new == truth:
            fixed.add(key)
        if old == truth:
            broken.add(key)
    corrected, regressed = disclosure.paired_counts(fixed, broken)
    if corrected is None:
        return _hidden(index)
    unseen_corrected, unseen_regressed = (
        (None, None)
        if unseen is None
        else disclosure.paired_counts(fixed & unseen, broken & unseen)
    )
    return {
        "entry_index": index,
        "corrected": corrected,
        "regressed": regressed,
        "unseen_corrected": unseen_corrected,
        "unseen_regressed": unseen_regressed,
        "removed_confusions": _confusions(removed, disclosure),
        "introduced_confusions": _confusions(added, disclosure),
    }


def _monthly_correctness(truths: Mapping[_Key, int], predictions: Mapping[_Key, int]) -> _Partition:
    groups: defaultdict[tuple[str, bool], set[_Key]] = defaultdict(set)
    for key, truth in truths.items():
        groups[key[0], predictions[key] == truth].add(key)
    return tuple(frozenset(group) for _, group in sorted(groups.items()))


def compare_experiment(
    windows: Sequence[Window],
    labels: Mapping[str, str],
    categories: tuple[str, ...],
    pairs: Mapping[int, PredictionPair],
) -> _Report:
    """Publish only anonymous counts for pairs with all expected visible test rows."""
    codes = {category: i for i, category in enumerate(categories)}
    truths: dict[_Key, int] = {}
    unseen: set[_Key] = set()
    for window in windows:
        seen = {labels[row_id] for row_id in window.train_ids}
        for row_id in window.test_ids:
            key = (window.month, row_id)
            category = labels[row_id]
            truths[key] = codes[category]
            if category not in seen:
                unseen.add(key)

    expected = set(truths)
    aligned: list[tuple[int, dict[_Key, int], dict[_Key, int]]] = []
    for index, pair in sorted(pairs.items()):
        before = _aligned(pair.original, expected, codes)
        after = _aligned(pair.variant, expected, codes)
        if before is not None and after is not None:
            aligned.append((index, before, after))
    margins = dict.fromkeys(
        _monthly_correctness(truths, arm) for _, before, after in aligned for arm in (before, after)
    )
    disclosure = _Disclosure(expected, tuple(margins))
    unseen_rows = disclosure.count(unseen)
    support = Counter(truths[key] for key in unseen)
    unseen_categories = (
        len(support)
        if unseen_rows is not None and all(n >= _MIN_GROUP for n in support.values())
        else None
    )
    # A rare monthly cell can be inferred from pooled transitions and the
    # ordinary report's exact monthly correctness margins at the matched seed.
    paired_outcomes = [
        Counter(
            (key[0], before[key] == truth, after[key] == truth) for key, truth in truths.items()
        )
        for _, before, after in aligned
    ]
    safe_changes = all(
        is_publishable(count, _MIN_GROUP)
        for outcomes in paired_outcomes
        for count in outcomes.values()
    )
    comparisons = [
        _compare(
            index, truths, before, after, disclosure, unseen if unseen_rows is not None else None
        )
        if safe_changes
        else _hidden(index)
        for index, before, after in aligned
    ]
    return {
        "n_test_rows": len(expected),
        "unseen_rows": unseen_rows,
        "unseen_categories": unseen_categories,
        "comparisons": comparisons,
    }
