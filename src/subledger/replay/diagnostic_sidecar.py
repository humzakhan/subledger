"""What `experiment.json` of a replay can hold, as groups of rows (SPEC-016 section 1.13).

The saved file is not read. Its counts are computed again from the aligned predictions: by the
current comparison of section 1.11, and by the three before it, because an older run may hold
their counts. Only a count that a version writes is returned, so a suppressed one is not taken
as public.
"""

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from subledger.replay.diagnostic_types import is_publishable
from subledger.replay.experiment import PredictionPair, compare_experiment
from subledger.replay.windows import Window

__all__ = ["sidecar_readers"]

_MIN_GROUP = 5
type _Rows = frozenset[str]
type _Name = tuple[object, ...]  # which written count
type _Cell = tuple[int, int]  # true and predicted category


@dataclass(frozen=True, slots=True)
class _Rules:
    unseen_transitions: bool  # counts among unseen categories
    paired: bool  # corrected and regressed together, or neither


# ae96a88, 9532beb and d51daea. Each checked pooled margins only.
_EARLIER = (_Rules(False, False), _Rules(True, False), _Rules(True, True))


@dataclass(frozen=True, slots=True)
class _Changes:
    fixed: _Rows
    broken: _Rows
    removed: Mapping[_Cell, _Rows]
    added: Mapping[_Cell, _Rows]
    right: tuple[_Rows, _Rows]  # the reference entry, then the compared entry


class _Written:
    """The pooled disclosure check of the earlier versions."""

    def __init__(self, rows: _Rows, right: Sequence[_Rows]) -> None:
        self.partitions: list[list[_Rows]] = [[rows], *([group, rows - group] for group in right)]

    def count(self, group: _Rows) -> bool:
        if not is_publishable(len(group), _MIN_GROUP):
            return False
        refined: list[list[_Rows]] = []
        for partition in self.partitions:
            split: list[_Rows] = []
            for part in partition:
                inside, outside = part & group, part - group
                if inside and outside and min(len(inside), len(outside)) < _MIN_GROUP:
                    return False
                split.extend(piece for piece in (inside, outside) if piece)
            refined.append(split)
        self.partitions = refined
        return True

    def paired(self, first: _Rows, second: _Rows) -> bool:
        previous = self.partitions
        if self.count(first) and self.count(second):
            return True
        self.partitions = previous
        return False


def _outcomes(change: _Changes, rows: _Rows) -> Counter[tuple[bool, bool]]:
    return Counter((row in change.right[0], row in change.right[1]) for row in rows)


def _earlier(
    rules: _Rules, rows: _Rows, unseen: _Rows, changes: Mapping[int, _Changes]
) -> list[_Name]:
    written = _Written(rows, [group for change in changes.values() for group in change.right])
    names: list[_Name] = []
    has_unseen = written.count(unseen)
    if has_unseen:
        names.append(("unseen",))
    safe = not rules.paired or all(
        is_publishable(count, _MIN_GROUP)
        for change in changes.values()
        for count in _outcomes(change, rows).values()
    )
    for index, change in sorted(changes.items()):
        if not safe:
            break
        transitions: list[tuple[str, _Rows]] = [
            ("corrected", change.fixed),
            ("regressed", change.broken),
        ]
        among: list[tuple[str, _Rows]] = [
            ("unseen_corrected", change.fixed & unseen),
            ("unseen_regressed", change.broken & unseen),
        ]
        pairs = [transitions, *([among] if rules.unseen_transitions and has_unseen else [])]
        if rules.paired:
            if not written.paired(change.fixed, change.broken):
                continue
            names.extend((index, name) for name, _ in transitions)
            if has_unseen and written.paired(among[0][1], among[1][1]):
                names.extend((index, name) for name, _ in among)
        else:
            names.extend(
                (index, name) for part in pairs for name, group in part if written.count(group)
            )
        for kind, cells in (("removed", change.removed), ("added", change.added)):
            names.extend(
                (index, kind, *cell)
                for cell, group in sorted(cells.items())
                if written.count(group)
            )
    return names


def _current(
    windows: Sequence[Window],
    labels: Mapping[str, str],
    categories: tuple[str, ...],
    pairs: Mapping[int, PredictionPair],
) -> list[_Name]:
    report = compare_experiment(windows, labels, categories, pairs)
    names: list[_Name] = [] if report["unseen_rows"] is None else [("unseen",)]
    for found in report["comparisons"]:
        index = found["entry_index"]
        names.extend(
            (index, name)
            for name, count in (
                ("corrected", found["corrected"]),
                ("regressed", found["regressed"]),
                ("unseen_corrected", found["unseen_corrected"]),
                ("unseen_regressed", found["unseen_regressed"]),
            )
            if count is not None
        )
        for kind, cells in (
            ("removed", found["removed_confusions"]),
            ("added", found["introduced_confusions"]),
        ):
            names.extend((index, kind, cell["truth"], cell["prediction"]) for cell in cells)
    return names


def _answers(
    rows: Sequence[Mapping[str, object]], expected: _Rows, codes: Mapping[str, int]
) -> dict[str, int] | None:
    found: dict[str, int] = {}
    for row in rows:
        key, label = str(row["row_id"]), str(row["label"])
        if key in found or label not in codes:
            return None
        found[key] = codes[label]
    return found if found.keys() == expected else None


def _changes(
    truths: Mapping[str, int], before: Mapping[str, int], after: Mapping[str, int]
) -> _Changes:
    removed: defaultdict[_Cell, set[str]] = defaultdict(set)
    added: defaultdict[_Cell, set[str]] = defaultdict(set)
    fixed: set[str] = set()
    broken: set[str] = set()
    for key, truth in truths.items():
        old, new = before[key], after[key]
        if old == new:
            continue
        if old != truth:
            removed[truth, old].add(key)
        else:
            broken.add(key)
        if new != truth:
            added[truth, new].add(key)
        else:
            fixed.add(key)
    return _Changes(
        frozenset(fixed),
        frozenset(broken),
        {cell: frozenset(keys) for cell, keys in removed.items()},
        {cell: frozenset(keys) for cell, keys in added.items()},
        (
            frozenset(k for k, truth in truths.items() if before[k] == truth),
            frozenset(k for k, truth in truths.items() if after[k] == truth),
        ),
    )


def _sets(unseen: _Rows, changes: Mapping[int, _Changes]) -> dict[_Name, _Rows]:
    """The rows of each count that a version can write."""
    found: dict[_Name, _Rows] = {("unseen",): unseen}
    for index, change in changes.items():
        found[index, "corrected"] = change.fixed
        found[index, "regressed"] = change.broken
        found[index, "unseen_corrected"] = change.fixed & unseen
        found[index, "unseen_regressed"] = change.broken & unseen
        for kind, cells in (("removed", change.removed), ("added", change.added)):
            found |= {(index, kind, *cell): group for cell, group in cells.items()}
    return found


def sidecar_readers(
    windows: Sequence[Window],
    labels: Mapping[str, str],
    categories: tuple[str, ...],
    pairs: Mapping[int, PredictionPair],
) -> list[list[_Rows]]:
    """The groups of each distinct file that a version could have written for these pairs."""
    codes = {category: place for place, category in enumerate(categories)}
    truths = {key: codes[labels[key]] for window in windows for key in window.test_ids}
    rows = frozenset(truths)
    unseen = frozenset(
        key
        for window in windows
        for seen in [{labels[row] for row in window.train_ids}]
        for key in window.test_ids
        if labels[key] not in seen
    )
    changes: dict[int, _Changes] = {}
    for index, pair in pairs.items():
        before = _answers(pair.original, rows, codes)
        after = _answers(pair.variant, rows, codes)
        if before is not None and after is not None:
            changes[index] = _changes(truths, before, after)

    versions = [_current(windows, labels, categories, pairs)]
    versions.extend(_earlier(rules, rows, unseen, changes) for rules in _EARLIER)
    sets = _sets(unseen, changes)
    distinct = dict.fromkeys(tuple(sets[name] for name in names) for names in versions)
    return [list(groups) for groups in distinct]
