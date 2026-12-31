"""Historical label and training-support diagnostics for monthly replay."""

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date

from subledger.replay.diagnostic_types import (
    DiagnosticInputs,
    DiagnosticSection,
    EvaluationRow,
    HistoryRow,
    is_publishable,
    safe_count,
)
from subledger.shapes.classify import payee_key

__all__ = ["analyze_windows"]

type _Outcome = tuple[bool, bool]
type _Counts = Counter[_Outcome]
type _Cohorts = dict[str, _Counts]

_KEY_FAMILIES = ("description", "merchant")
_SIGNALS = ("conflict", "reference_unseen", "drift")
_FREQUENCY_BINS = ((0, "0"), (1, "1"), (4, "2-4"), (9, "5-9"))
_VOLUME_BINS = ((0, "0"), (99, "1-99"), (499, "100-499"), (999, "500-999"))
_MONTH_MINIMUM = 2


@dataclass(frozen=True, slots=True)
class _KeyHistory:
    categories: Counter[int] = field(default_factory=Counter[int])
    months: defaultdict[tuple[int, int], Counter[int]] = field(
        default_factory=lambda: defaultdict(Counter)
    )

    def has_drift(self) -> bool:
        recent = sorted(self.months)[-2:]
        if len(recent) < _MONTH_MINIMUM:
            return False
        earlier, latest = (_unique_mode(self.months[month]) for month in recent)
        return earlier is not None and latest is not None and earlier != latest


def _unique_mode(categories: Counter[int]) -> int | None:
    if categories.total() < _MONTH_MINIMUM:
        return None
    (category, count), *runner_up = categories.most_common(2)
    if runner_up and runner_up[0][1] == count:
        return None
    return category


def _keys(row: HistoryRow | EvaluationRow) -> tuple[str, str]:
    return " ".join(row.text.casefold().split()), row.key or payee_key(row.merchant)


def _month(row: HistoryRow) -> tuple[int, int] | None:
    day = row.context.get("day")
    if not isinstance(day, str):
        return None
    try:
        parsed = date.fromisoformat(day)
    except ValueError:
        return None
    return parsed.year, parsed.month


def _bucket(count: int, bins: Sequence[tuple[int, str]], final: str) -> str:
    return next((name for upper, name in bins if count <= upper), final)


def _window(
    inputs: DiagnosticInputs,
    families: Mapping[str, _Cohorts],
    signals: Mapping[str, _Cohorts],
    masks: Mapping[str, set[str]],
) -> None:
    indexes: dict[str, dict[str, _KeyHistory]] = {family: {} for family in _KEY_FAMILIES}
    categories = Counter(row.category for row in inputs.history)
    for row in inputs.history:
        month = _month(row)
        for family, key in zip(_KEY_FAMILIES, _keys(row), strict=True):
            if not key:
                continue
            index = indexes[family]
            if key not in index:
                index[key] = _KeyHistory()
            evidence = index[key]
            evidence.categories[row.category] += 1
            if month is not None:
                evidence.months[month][row.category] += 1

    drift_keys = {
        family: {key for key, evidence in index.items() if evidence.has_drift()}
        for family, index in indexes.items()
    }
    volume = _bucket(len(inputs.history), _VOLUME_BINS, "1000+")
    for row in inputs.evaluation:
        outcome = (row.original == row.reference, row.reranked == row.reference)
        category = _bucket(categories[row.reference], _FREQUENCY_BINS, "10+")
        families["category_frequency"].setdefault(category, Counter())[outcome] += 1
        families["training_volume"].setdefault(volume, Counter())[outcome] += 1
        for family, key in zip(_KEY_FAMILIES, _keys(row), strict=True):
            evidence = indexes[family].get(key)
            frequency = evidence.categories.total() if evidence is not None else 0
            bucket = _bucket(frequency, _FREQUENCY_BINS, "10+") if key else "unavailable"
            families[f"{family}_frequency"].setdefault(bucket, Counter())[outcome] += 1
            flags = (
                evidence is not None and len(evidence.categories) > 1,
                evidence is not None and row.reference not in evidence.categories,
                key in drift_keys[family],
            )
            for signal, flagged in zip(_SIGNALS, flags, strict=True):
                name = f"{family}_{signal}"
                signals[name].setdefault("present" if flagged else "other", Counter())[outcome] += 1
                if flagged:
                    masks[name].add(row.row_id)


def _correct(outcomes: _Counts, arm: int) -> int:
    return sum(count for outcome, count in outcomes.items() if outcome[arm])


def _publish(cohorts: _Cohorts, min_group: int) -> dict[str, dict[str, int]]:
    sizes = {name: counts.total() for name, counts in sorted(cohorts.items())}
    hidden = {name for name, size in sizes.items() if size < min_group}
    visible = sizes.keys() - hidden
    if hidden and visible:
        # Include a second cohort in the remainder exposed by the overall total.
        secondary = max(visible, key=lambda name: (sizes[name], name))
        visible.remove(secondary)

    result = {name: {"n": sizes[name]} for name in sorted(visible)}
    for arm, metric in enumerate(("original_correct", "reranked_correct")):
        correct = {name: _correct(counts, arm) for name, counts in cohorts.items()}
        disclosed = {
            name: correct[name]
            for name in result
            if safe_count(correct[name], sizes[name], min_group) is not None
        }
        undisclosed = sizes.keys() - disclosed.keys()
        remainder_correct = sum(correct[name] for name in undisclosed)
        remainder_wrong = sum(sizes[name] - correct[name] for name in undisclosed)
        if is_publishable(remainder_correct, min_group) and is_publishable(
            remainder_wrong, min_group
        ):
            for name, count in disclosed.items():
                result[name][metric] = count
    return result


def analyze_windows(windows: Sequence[DiagnosticInputs], *, min_group: int) -> DiagnosticSection:
    """Pool REQ-016-34 cohorts after computing evidence within each window."""
    families: dict[str, _Cohorts] = {
        name: {}
        for name in (
            "description_frequency",
            "merchant_frequency",
            "category_frequency",
            "training_volume",
        )
    }
    signals: dict[str, _Cohorts] = {
        f"{family}_{signal}": {} for family in _KEY_FAMILIES for signal in _SIGNALS
    }
    masks: dict[str, set[str]] = {name: set() for name in signals}
    for inputs in windows:
        _window(inputs, families, signals, masks)

    aggregates: dict[str, object] = {
        name: _publish(cohorts, min_group) for name, cohorts in families.items()
    }
    published_signals: dict[str, dict[str, int]] = {}
    for name, cohorts in signals.items():
        published = _publish(cohorts, min_group)
        if "present" in published:
            published_signals[name] = published["present"]
    aggregates["signals"] = published_signals
    return DiagnosticSection(
        aggregates=aggregates, masks={name: frozenset(ids) for name, ids in masks.items()}
    )
