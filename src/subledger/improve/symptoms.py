"""The P1 symptoms of the dev rows (SPEC-018 section 1.3). Counts, rates and label names only."""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final

from subledger.improve.menu import Menu
from subledger.improve.models import Symptom

__all__ = ["DevRow", "find_symptoms"]

_SMALL: Final = 5
_HIDDEN: Final = "fewer than 5"
_LABELS_SHOWN: Final = 3


@dataclass(frozen=True, slots=True)
class DevRow:
    """One dev row as the check sees it. `key` is the normalised group key, "" for none."""

    key: str
    truth: str
    predicted: str
    filed: bool


def _count(rows: int) -> int | str:
    return _HIDDEN if 0 < rows < _SMALL else rows


def _small_rest(part: int, total: int) -> bool:
    return 0 < total - part < _SMALL


def _at_least(part: int, total: int, rows: int, percent: int) -> bool:
    return part >= rows and part > 0 and part * 100 >= percent * total


def find_symptoms(
    menu: Menu,
    dev: Sequence[DevRow],
    train_keys: frozenset[str],
    train_labels: Mapping[str, int],
    *,
    plateau: bool,
) -> list[Symptom]:
    """The symptoms that fire, ranked by rows at stake and then by menu order."""
    held = [row for row in dev if not row.filed]
    wrong = [row for row in dev if row.predicted != row.truth]
    new = sum(row.key not in train_keys for row in held)
    right = sum(row.predicted == row.truth for row in held)
    # A shown total must not give away a small group by subtraction (REQ-018-06).
    hide_held = _small_rest(new, len(held)) or _small_rest(right, len(held))
    found: dict[str, Symptom] = {}

    def add(
        name: str,
        rows: int,
        total: tuple[str, int] | None = None,
        labels: Sequence[str] = (),
        *,
        hidden: bool = False,  # the total would give a small group back
    ) -> None:
        # With no `total`, `rows` is that total. A count under 5 is not stated exactly anyway.
        withheld = hidden and total is None and rows >= _SMALL
        measured: dict[str, int | float | str] = {"rows": "not shown" if withheld else _count(rows)}
        if total is not None:
            word, size = total
            if not (hidden or _small_rest(rows, size) or 0 < size < _SMALL):
                measured[word] = size
                measured["share"] = round(rows / size, 3)
        for number, label in enumerate(labels, start=1):
            measured[f"label_{number}"] = label
        found[name] = Symptom(
            id=name,
            measured=measured,
            rows_at_stake=0 if withheld or rows < _SMALL else rows,
            options=list(menu.symptoms[name].options),
        )

    for name, part in (("new_values_held", new), ("right_but_held", right)):
        rule = menu.symptoms.get(name)
        if rule is not None and _at_least(part, len(held), rule.min_rows, rule.min_percent):
            add(name, part, ("held_rows", len(held)), hidden=hide_held)

    rule = menu.symptoms.get("confused_pair")
    pairs = Counter(tuple(sorted((row.truth, row.predicted))) for row in wrong)
    if rule is not None and pairs:
        pair, rows = min(pairs.items(), key=lambda item: (-item[1], item[0]))
        if _at_least(rows, len(wrong), rule.min_rows, rule.min_percent):
            add("confused_pair", rows, ("wrong_rows", len(wrong)), pair)

    rule = menu.symptoms.get("rare_label")
    if rule is not None:
        missed = Counter(row.truth for row in dev if not row.filed or row.predicted != row.truth)
        rare = {
            label: rows
            for label, rows in missed.items()
            if train_labels.get(label, 0) < rule.max_train_rows and rows >= rule.min_rows
        }
        if rare:
            names = sorted(rare, key=lambda label: (-rare[label], label))
            add("rare_label", sum(rare.values()), labels=names[:_LABELS_SHOWN])

    if plateau and held and "settings_used_up" in menu.symptoms:
        add("settings_used_up", len(held), hidden=hide_held)

    order = list(menu.symptoms)
    return sorted(found.values(), key=lambda s: (-s.rows_at_stake, order.index(s.id)))[:5]
