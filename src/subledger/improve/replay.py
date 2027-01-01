"""Advice for a replay from its pooled counts (SPEC-018 section 1.6).

It reads counts only and returns counts and fixed text. A table with a small count is not shown,
and no rule fires on it. Every month of a finished replay counts as read, so nothing here says
that a target is met or asks for another setting.
"""

from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from typing import Final

from subledger.improve.menu import Menu, load_menu
from subledger.improve.models import Improve, NextOption, ReplayEvidence, State, Symptom
from subledger.replay.report import Counts, PooledCounts

__all__ = ["ReplayFacts", "advise", "check_counts"]

_SMALL: Final = 5
_GUIDE: Final = "docs/exercises/replay-advice.md#paired-replay-with-evidence-confidence"
_NEXT: Final = (
    "These months are read, so this is development evidence only. Take the first step, and check "
    "any fix on a later month that no decision has read."
)
_QUIET: Final = (
    "No rule fired. This is not a pass: these months are development evidence only, and only the "
    "final test decides."
)
_WITHHELD: Final = " Some counts are too small to show, so a missing item is not a pass."
_CANNOT: Final = (
    "The replay does not hold enough evidence for this entry. Finish every month of every seed, "
    "or use a replay with more rows."
)


@dataclass(frozen=True, slots=True)
class ReplayFacts:
    """One entry of a replay, summed over its months and seeds."""

    run_id: str
    entry: str
    pooled: PooledCounts
    complete: bool  # every seed succeeded and has every month
    n_months: int
    n_seeds: int
    n_settings_tried: int
    max_accepted_error: Fraction
    coverage: float
    current_isolation_tier: str  # now, not at the replay: the report records neither
    current_scorer_hash: str
    uncalibrated_rerank: bool = False  # a dedicated reranker entry without `rerank_confidence`


def _cells(counts: Counts) -> tuple[int, int, int, int]:
    """Right filed, wrong filed, right held and wrong held. Raises `ValueError` on a bad count."""
    filed_right = counts.n_filed - counts.filed_errors
    held_right = counts.n_correct - filed_right
    held_wrong = counts.n_rows - counts.n_filed - held_right
    cells = (filed_right, counts.filed_errors, held_right, held_wrong)
    if min(cells) < 0:
        raise ValueError("The counts do not add up.")
    return cells


def check_counts(counts: PooledCounts) -> None:
    """Raise `ValueError` on a negative cell, or when repeat and new rows are not all rows.

    A sum over months can hide one impossible month, so each month is checked too.
    """
    parts = zip(_cells(counts.repeat), _cells(counts.new), strict=True)
    if _cells(counts) != tuple(a + b for a, b in parts):
        raise ValueError("The counts do not add up.")


def _withheld(pooled: PooledCounts, floor: int) -> list[str]:
    """The tables that hold a count from 1 to under `floor`, or depend on one that does."""

    def shown(*cells: int) -> bool:
        return all(cell == 0 or cell >= floor for cell in cells)

    split = (*_cells(pooled.repeat), *_cells(pooled.new))
    filed_right, errors, held_right, held_wrong = _cells(pooled)
    filed = pooled.n_rows >= floor and shown(pooled.n_filed, pooled.n_rows - pooled.n_filed)
    wrong = filed and shown(errors, filed_right)
    tables = {
        "filed": filed,
        "filed_errors": wrong,
        "held_right": wrong and shown(held_right, held_wrong),
        "repeat_new": filed and shown(*split),
    }
    return [name for name, visible in tables.items() if not visible]


def _items(facts: ReplayFacts, menu: Menu, withheld: list[str]) -> list[Symptom]:
    """The items that fire, in menu order. Each reads only tables that are shown."""
    pooled = facts.pooled
    filed = pooled.n_filed
    held = pooled.n_rows - filed
    split = "repeat_new" not in withheld
    low = "filed" not in withheld and filed < Fraction(str(facts.coverage)) * pooled.n_rows

    def errors() -> tuple[int, dict[str, int | float | str]] | None:
        wrong = pooled.filed_errors
        if "filed_errors" in withheld or not filed:
            return None
        if Fraction(wrong, filed) <= facts.max_accepted_error:
            return None
        measured: dict[str, int | float | str] = {
            "filed_errors": wrong,
            "filed_rows": filed,
            "share": round(wrong / filed, 4),
            "limit": float(facts.max_accepted_error),
        }
        if split:
            measured["repeat_key_filed_errors"] = pooled.repeat.filed_errors
            measured["new_key_filed_errors"] = pooled.new.filed_errors
        return wrong, measured

    def part(name: str, word: str, rows: int) -> tuple[int, dict[str, int | float | str]] | None:
        rule = menu.replay[name]
        if not low or not rows or rows < rule.min_rows or rows * 100 < rule.min_percent * held:
            return None
        return rows, {word: rows, "held_rows": held, "share": round(rows / held, 4)}

    def right() -> tuple[int, dict[str, int | float | str]] | None:
        if "held_right" in withheld:
            return None
        return part("right_but_deferred", "right_held_rows", _cells(pooled)[2])

    def new() -> tuple[int, dict[str, int | float | str]] | None:
        if not split:
            return None
        return part(
            "new_keys_deferred", "new_key_held_rows", pooled.new.n_rows - pooled.new.n_filed
        )

    checks: dict[str, Callable[[], tuple[int, dict[str, int | float | str]] | None]] = {
        "filed_errors_over_limit": errors,
        "right_but_deferred": right,
        "new_keys_deferred": new,
    }
    items: list[Symptom] = []
    for name, rule in menu.replay.items():
        found = checks[name]()
        if found is None:
            continue
        rows, measured = found
        items.append(
            Symptom(
                id=name,
                measured=measured,
                rows_at_stake=rows,
                options=[rule.option],
                stop=rule.stop,
                guide=_GUIDE
                if name == "right_but_deferred" and facts.uncalibrated_rerank
                else None,
            )
        )
    return items


def advise(facts: ReplayFacts, menu: Menu | None = None) -> Improve:
    """The same facts give the same result. Raises `ValueError` on counts that do not add up."""
    menu = menu or load_menu()
    check_counts(facts.pooled)
    withheld = _withheld(facts.pooled, _SMALL * facts.n_seeds)
    state: State = "development_only"
    items: list[Symptom] = []
    if not facts.complete or "filed" in withheld:
        state, text = "cannot_tell", _CANNOT
    else:
        items = _items(facts, menu, withheld)
        text = (_NEXT if items else _QUIET) + (_WITHHELD if withheld else "")
    options: list[NextOption] = []
    for name in dict.fromkeys(item.options[0] for item in items):
        option = menu.options[name]
        options.append(
            NextOption(
                id=name,
                summary=option.summary,
                who=option.who,
                status="needs_person",
                reason="Only a person can do this step.",
                cost=option.cost,
                call=None,
            )
        )
    return Improve(
        state=state,
        checks=[],
        symptoms=items,
        options=options,
        next=text,
        replay=ReplayEvidence(
            run_id=facts.run_id,
            entry=facts.entry,
            n_months=facts.n_months,
            n_seeds=facts.n_seeds,
            n_settings_tried=facts.n_settings_tried,
            current_isolation_tier=facts.current_isolation_tier,
            current_scorer_hash=facts.current_scorer_hash,
            withheld=withheld if facts.complete else [],
        ),
    )
