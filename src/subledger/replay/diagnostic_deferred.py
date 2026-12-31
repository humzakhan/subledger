"""Deferred rows of the combined category evidence replay (SPEC-016 section 1.13).

A release is one group name for each test row. It is published only when no cell is small and
when it gives no small group back beside what is already public.
"""

from collections import Counter, defaultdict
from collections.abc import Hashable, Sequence

from subledger.replay.diagnostic_filing import coverage
from subledger.replay.diagnostic_types import (
    DiagnosticInputs,
    EvaluationRow,
    is_publishable,
    safe_count,
)
from subledger.replay.errors import ReplayError

__all__ = ["deferred_report"]

type _Release = tuple[Hashable, ...]  # one group for each test row, in one fixed order
type _Node = tuple[int, Hashable]
type _Table = dict[str, dict[str, int | None] | None]

_MARGINS = (
    (-0.01, "-0.01_to_0"),
    (-0.05, "-0.05_to_-0.01"),
    (-0.10, "-0.10_to_-0.05"),
    (-0.20, "-0.20_to_-0.10"),
    (-0.50, "-0.50_to_-0.20"),
)
_BELOW = "below_-0.50"
_NO_THRESHOLD = "no_threshold"
_VOLUMES = ((0, "0"), (1, "1"), (4, "2-4"), (9, "5-9"))
_MANY = "10+"
_TOTAL = "deferred"


def _linked(links: dict[_Node, set[_Node]], start: _Node, end: _Node) -> bool:
    """Whether another path than the direct edge joins the two groups."""
    seen = {start}
    waiting = [node for node in links[start] if node != end]
    while waiting:
        node = waiting.pop()
        if node == end:
            return True
        if node not in seen:
            seen.add(node)
            waiting.extend(links[node])
    return False


def _gives_back(release: _Release, known: _Release, minimum: int) -> bool:
    """Whether the sizes of both releases fix a small joint group that neither one states.

    With the empty combinations known, the group sizes fix a joint group exactly when no other
    chain of joint groups links its two sides.
    """
    joint = Counter(zip(release, known, strict=True))
    new, old = Counter(release), Counter(known)
    links: defaultdict[_Node, set[_Node]] = defaultdict(set)
    for first, second in joint:
        links[0, first].add((1, second))
        links[1, second].add((0, first))
    return any(
        count < minimum
        and count not in (new[first], old[second])  # that size is already stated
        and not _linked(links, (0, first), (1, second))
        for (first, second), count in joint.items()
    )


class _Releases:
    def __init__(self, known: Sequence[_Release], minimum: int) -> None:
        self.known = list(known)
        self.minimum = minimum

    def allows(self, release: _Release) -> bool:
        return not any(_gives_back(release, known, self.minimum) for known in self.known)


def _public(windows: Sequence[DiagnosticInputs], minimum: int) -> list[_Release]:
    """The groups that `report.json` states, or that `experiment.json` can state."""
    reference: list[Hashable] = []
    combined: list[Hashable] = []
    moved: list[Hashable] = []
    unseen: list[Hashable] = []
    removed: list[tuple[int, int] | None] = []
    added: list[tuple[int, int] | None] = []
    for index, window in enumerate(windows):
        keys = {row.key for row in window.history if row.key}
        trained = {row.category for row in window.history}
        for row in window.evaluation:
            before = row.original == row.reference
            after = row.reranked == row.reference
            repeat = row.key in keys
            reference.append((index, repeat, row.original_filed, before))
            combined.append((index, repeat, row.reranked_filed, after))
            change = "corrected" if after and not before else "neither"
            change = "regressed" if before and not after else change
            moved.append(change)
            unseen.append((row.reference not in trained, change))
            changed = row.original != row.reranked
            removed.append((row.reference, row.original) if changed and not before else None)
            added.append((row.reference, row.reranked) if changed and not after else None)
    releases: list[_Release] = [tuple(part) for part in (reference, combined, moved, unseen)]
    for cells in (removed, added):
        sizes = Counter(cells)
        releases.append(tuple(cell if sizes[cell] >= minimum else None for cell in cells))
    return releases


def _attempt(
    names: Sequence[str],
    values: Sequence[str | None],
    right: Sequence[bool],
    releases: _Releases,
    *,
    split: bool,
) -> _Table | None:
    """One table with secondary suppression, or None when it cannot be published."""
    minimum = releases.minimum
    kinds = (True, False) if split else (None,)
    strata = [flag if split else None for flag in right]
    cells = Counter(
        (value, kind) for value, kind in zip(values, strata, strict=True) if value is not None
    )
    size = {name: sum(cells[name, kind] for kind in kinds) for name in names}
    shown = [n for n in names if all(is_publishable(cells[n, k], minimum) for k in kinds)]
    while True:
        rest = Counter(
            kind
            for value, kind in zip(values, strata, strict=True)
            if value is not None and value not in shown
        )
        if all(is_publishable(rest[kind], minimum) for kind in kinds):
            break
        filled = [name for name in shown if size[name]]
        if not filled:
            return None
        shown.remove(min(filled, key=lambda name: (size[name], name)))
    release: _Release = tuple(
        ("filed", kind) if value is None else (value if value in shown else "withheld", kind)
        for value, kind in zip(values, strata, strict=True)
    )
    if not releases.allows(release):
        return None
    releases.known.append(release)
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
    releases: _Releases,
    *,
    split: bool,
) -> _Table | None:
    """Right and wrong counts when they are safe, else row counts, else nothing."""
    found = _attempt(names, values, right, releases, split=True) if split else None
    return found or _attempt(names, values, right, releases, split=False)


def _margin(row: EvaluationRow) -> str:
    if row.reranked_threshold is None:
        return _NO_THRESHOLD
    if row.reranked_score is None:
        raise ReplayError("A deferred row has no saved score.")
    gap = row.reranked_score - row.reranked_threshold
    return next((name for low, name in _MARGINS if gap >= low), _BELOW)


def _familiar(value: str, seen: set[str], missing: str) -> str:
    if not value:
        return missing
    return "seen" if value in seen else "unseen"


def _folded(text: str) -> str:
    return " ".join(text.casefold().split())


def _deferred(windows: Sequence[DiagnosticInputs], releases: _Releases) -> dict[str, object]:
    minimum = releases.minimum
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
    split = all(is_publishable(n[flag], minimum) for n in (filed, held) for flag in (True, False))
    total = None
    if safe_count(rows, len(right), minimum) is not None:
        total = _table((_TOTAL,), deferred, right, releases, split=split)
    shown = (total or {}).get(_TOTAL) or {"rows": None, "correct": None, "wrong": None}
    split = split and shown["correct"] is not None  # a table split would add up to it
    report: dict[str, object] = {"totals": shown}
    # A monthly paired cell that is small withholds transitions, as in section 1.11.
    transitions = all(is_publishable(count, minimum) for count in paired.values())
    for name, column in values.items():
        report[name] = (
            _table(
                names[name],
                column,
                right,
                releases,
                split=split and (transitions or name != "by_label_agreement"),
            )
            if total is not None
            else None
        )
    return report


def deferred_report(windows: Sequence[DiagnosticInputs], *, min_group: int) -> dict[str, object]:
    """Pool the deferred tables first, then the coverage curves that are still safe."""
    releases = _Releases(_public(windows, min_group), min_group)
    deferred = _deferred(windows, releases)
    order = [row.row_id for window in windows for row in window.evaluation]

    def admit(*groups: frozenset[str]) -> bool:
        return releases.allows(tuple(tuple(key in group for group in groups) for key in order))

    curves = coverage(windows, min_group=min_group, targets=False, admit=admit)
    curves["reference"] = curves.pop("original")
    curves["combined"] = curves.pop("reranked")
    return {"deferred": deferred, "combined_shortlist_hit": None, "coverage": curves}
