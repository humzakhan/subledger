"""Deferred rows of the combined category evidence replay (SPEC-016 section 1.13).

Every count goes through one disclosure check against what the replay already states for every
entry and against the earlier counts of this report.
"""

from collections import Counter, defaultdict
from collections.abc import Hashable, Sequence
from decimal import Decimal

from subledger.replay.diagnostic_disclosure import Disclosure, Group
from subledger.replay.diagnostic_filing import coverage
from subledger.replay.diagnostic_types import (
    Answers,
    DiagnosticInputs,
    EvaluationRow,
    is_publishable,
    safe_count,
)
from subledger.replay.errors import ReplayError

__all__ = ["deferred_report"]

type _Table = dict[str, dict[str, int | None] | None]

_MIN_GROUP = 5
_MARGINS = (
    (Decimal("-0.01"), "-0.01_to_0"),
    (Decimal("-0.05"), "-0.05_to_-0.01"),
    (Decimal("-0.10"), "-0.10_to_-0.05"),
    (Decimal("-0.20"), "-0.20_to_-0.10"),
    (Decimal("-0.50"), "-0.50_to_-0.20"),
)
_BELOW = "below_-0.50"
_NO_THRESHOLD = "no_threshold"
_VOLUMES = ((0, "0"), (1, "1"), (4, "2-4"), (9, "5-9"))
_MANY = "10+"
_TOTAL = "deferred"
_CUTOFFS = (0.99, 0.95, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2)


def _groups(values: Sequence[Hashable]) -> list[Group]:
    """The rows of each value. A row without a value is in no group."""
    found: defaultdict[Hashable, set[int]] = defaultdict(set)
    for position, value in enumerate(values):
        if value is not None:
            found[value].add(position)
    return [frozenset(rows) for rows in found.values()]


def _readers(windows: Sequence[DiagnosticInputs], others: Sequence[Answers]) -> list[list[Group]]:
    """What `report.json` states, then that with what `experiment.json` can also state."""
    rows: list[tuple[int, bool, bool, EvaluationRow]] = []
    for index, window in enumerate(windows):
        keys = {row.key for row in window.history if row.key}
        trained = {row.category for row in window.history}
        rows.extend(
            (index, row.key in keys, row.reference not in trained, row) for row in window.evaluation
        )
    reference: Answers = {r.row_id: (r.original, r.original_filed) for *_, r in rows}
    combined: Answers = {r.row_id: (r.reranked, r.reranked_filed) for *_, r in rows}
    monthly: list[Group] = []
    paired: list[Group] = _groups([True if unseen else None for _, _, unseen, _ in rows])
    for arm in (reference, combined, *others):
        answers = [arm.get(row.row_id) for *_, row in rows]
        monthly += _groups(
            [
                None if answer is None else (index, repeat, answer[1], answer[0] == row.reference)
                for (index, repeat, _, row), answer in zip(rows, answers, strict=True)
            ]
        )
        present = [answer for answer in answers if answer is not None]
        if arm is reference or len(present) != len(rows):
            continue  # the experiment compares only an entry with every planned row
        moved: list[str | None] = []
        removed: list[tuple[int, int] | None] = []
        added: list[tuple[int, int] | None] = []
        for (*_, row), (category, _) in zip(rows, present, strict=True):
            before, after = row.original == row.reference, category == row.reference
            change = "corrected" if after and not before else None
            moved.append("regressed" if before and not after else change)
            changed = row.original != category
            removed.append((row.reference, row.original) if changed and not before else None)
            added.append((row.reference, category) if changed and not after else None)
        paired += _groups(moved)
        paired += _groups(
            [
                (found, row[2]) if found and row[2] else None
                for found, row in zip(moved, rows, strict=True)
            ]
        )
        for cells in (removed, added):
            paired += [group for group in _groups(cells) if len(group) >= _MIN_GROUP]
    return [monthly, monthly + paired]


def _attempt(
    names: Sequence[str],
    values: Sequence[str | None],
    right: Sequence[bool],
    disclosure: Disclosure,
    *,
    split: bool,
) -> _Table | None:
    """One table with secondary suppression, or None when it cannot be published."""
    kinds = (True, False) if split else (None,)
    members: defaultdict[tuple[str, bool | None], set[int]] = defaultdict(set)
    for position, (value, flag) in enumerate(zip(values, right, strict=True)):
        if value is not None:
            members[value, flag if split else None].add(position)
    cells = {(name, kind): len(members.get((name, kind), ())) for name in names for kind in kinds}
    size = {name: sum(cells[name, kind] for kind in kinds) for name in names}
    shown = [n for n in names if all(is_publishable(cells[n, k], _MIN_GROUP) for k in kinds)]
    while True:
        rest = Counter(
            flag if split else None
            for value, flag in zip(values, right, strict=True)
            if value is not None and value not in shown
        )
        filled = [name for name in shown if size[name]]
        if all(is_publishable(rest[kind], _MIN_GROUP) for kind in kinds) and disclosure.admit(
            *(frozenset(members[name, kind]) for name in filled for kind in kinds)
        ):
            break
        if not filled:
            return None
        shown.remove(min(filled, key=lambda name: (size[name], name)))
    if any(size.values()) and not any(size[name] for name in shown):
        return None
    return {
        name: {
            "rows": size[name],
            "correct": cells[name, True] if split else None,
            "wrong": cells[name, False] if split else None,
        }
        if name in shown
        else None
        for name in names
    }


def _table(
    names: Sequence[str],
    values: Sequence[str | None],
    right: Sequence[bool],
    disclosure: Disclosure,
    *,
    split: bool,
) -> _Table | None:
    """Right and wrong counts when they are safe, else row counts, else nothing."""
    found = _attempt(names, values, right, disclosure, split=True) if split else None
    return found or _attempt(names, values, right, disclosure, split=False)


def _margin(row: EvaluationRow) -> str:
    if row.reranked_threshold is None:
        return _NO_THRESHOLD
    if row.reranked_score is None:
        raise ReplayError("A deferred row has no saved score.")
    # The saved values are decimals. Binary subtraction would move a value off its bound.
    gap = Decimal(str(row.reranked_score)) - Decimal(str(row.reranked_threshold))
    return next((name for low, name in _MARGINS if gap >= low), _BELOW)


def _familiar(value: str, seen: set[str], missing: str) -> str:
    if not value:
        return missing
    return "seen" if value in seen else "unseen"


def _folded(text: str) -> str:
    return " ".join(text.casefold().split())


def _deferred(windows: Sequence[DiagnosticInputs], disclosure: Disclosure) -> dict[str, object]:
    names: dict[str, tuple[str, ...]] = {
        "by_score_margin": (*(name for _, name in _MARGINS), _BELOW, _NO_THRESHOLD),
        "by_label_agreement": ("agree", "disagree"),
        "by_predicted_category_train_rows": (*(name for _, name in _VOLUMES), _MANY),
        "by_merchant_familiarity": ("seen", "unseen", "no_key"),
        "by_text_familiarity": ("seen", "unseen", "empty"),
    }
    values: dict[str, list[str | None]] = {name: [] for name in names}
    right: list[bool] = []
    paired: Counter[tuple[int, bool, bool]] = Counter()
    for index, window in enumerate(windows):
        # The history of a window is its outer train part. Tune and test rows are not in it.
        keys = {row.key for row in window.history if row.key}
        texts = {_folded(row.text) for row in window.history}
        volume = Counter(row.category for row in window.history)
        for row in window.evaluation:
            after = row.reranked == row.reference
            right.append(after)
            paired[index, row.original == row.reference, after] += 1
            found = (
                None
                if row.reranked_filed
                else (
                    _margin(row),
                    "agree" if row.original == row.reranked else "disagree",
                    next((n for high, n in _VOLUMES if volume[row.reranked] <= high), _MANY),
                    _familiar(row.key, keys, "no_key"),
                    _familiar(_folded(row.text), texts, "empty"),
                )
            )
            for place, column in enumerate(values.values()):
                column.append(None if found is None else found[place])
    deferred = [None if value is None else _TOTAL for value in values["by_score_margin"]]
    rows = sum(value is not None for value in deferred)
    filed = Counter(flag for value, flag in zip(deferred, right, strict=True) if value is None)
    held = Counter(flag for value, flag in zip(deferred, right, strict=True) if value is not None)
    # Right and wrong counts need the deferred cells and their complements, the filed cells.
    split = all(
        is_publishable(n[flag], _MIN_GROUP) for n in (filed, held) for flag in (True, False)
    )
    total = None
    if safe_count(rows, len(right), _MIN_GROUP) is not None:
        total = _table((_TOTAL,), deferred, right, disclosure, split=split)
    shown = (total or {}).get(_TOTAL) or {"rows": None, "correct": None, "wrong": None}
    split = split and shown["correct"] is not None  # a table split would add up to it
    report: dict[str, object] = {"totals": shown}
    # A monthly paired cell that is small withholds transitions, as in section 1.11.
    transitions = all(is_publishable(count, _MIN_GROUP) for count in paired.values())
    for name, column in values.items():
        report[name] = (
            _table(
                names[name],
                column,
                right,
                disclosure,
                split=split and (transitions or name != "by_label_agreement"),
            )
            if total is not None
            else None
        )
    return report


def deferred_report(
    windows: Sequence[DiagnosticInputs], *, others: Sequence[Answers] = ()
) -> dict[str, object]:
    """Pool the deferred tables first, then the coverage points that are still safe.

    `others` are the saved answers of the replay's other entries, whose counts are public.
    """
    order = [row.row_id for window in windows for row in window.evaluation]
    position = {row_id: place for place, row_id in enumerate(order)}
    disclosure = Disclosure(len(order), _readers(windows, others))
    deferred = _deferred(windows, disclosure)

    def admit(*groups: frozenset[str]) -> bool:
        return disclosure.admit(*(frozenset(position[key] for key in group) for group in groups))

    curves = coverage(windows, min_group=_MIN_GROUP, admit=admit, cutoffs=_CUTOFFS)
    curves["reference"] = curves.pop("original")
    curves["combined"] = curves.pop("reranked")
    return {
        "deferred": deferred,
        "combined_shortlist_hit": None,
        "coverage": curves,
        "disclosure_check_too_large": disclosure.too_large,
    }
