"""Neighbour and context diagnostics of a monthly replay (SPEC-016 1.10, REQ-016-35).

Every test row is compared with the earlier train rows of its own window only. Rows are pooled
across windows first and suppressed afterwards. The aggregates hold counts, rates and fixed
keys: no row ID, text, payee, context value or category. Nothing is fitted.

Two published sets of rows must not differ by a small group. So a figure is withheld when the
rows in one set and not in another, or their outcomes, fall below the floor.
"""

import math
from bisect import bisect_right
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date

from subledger.core import ErrorCode, SubledgerError
from subledger.replay.diagnostic_types import (
    DiagnosticInputs,
    DiagnosticSection,
    EvaluationRow,
    HistoryRow,
    Neighbour,
    is_publishable,
    safe_count,
)

__all__ = ["analyze", "analyze_windows"]

_KS = (1, 5, 10, 20)
_MASK_K = 5  # the vote whose rescues and regressions are offered for intersection
_SCORE_EDGES = (0.5, 0.6, 0.7, 0.8, 0.9, 0.95)  # fixed: never chosen from a result
_MARGIN_EDGES = (-0.1, -0.05, 0.0, 0.05, 0.1)
_DAY_EDGES = (8, 36, 101)
_DAY_BINS = ("within_7", "days_8_35", "days_36_100", "over_100")
_PLAIN_FEATURES = ("currency", "direction", "account_type")
_FEATURES = (*_PLAIN_FEATURES, "amount_size", "weekday", "day_of_month")
_PAIRED = ("both", "gained", "lost", "neither")
_FAMILIES: dict[str, tuple[str, ...]] = {
    "all": ("all",),
    "route": ("model", "lookup"),
    "original": ("right", "wrong"),
    "reranked": ("right", "wrong"),
    "payee": ("seen", "new", "no_key"),
    "payee_by_original": (
        "seen_right",
        "seen_wrong",
        "new_right",
        "new_wrong",
        "no_key_right",
        "no_key_wrong",
    ),
    "days_since_payee": (*_DAY_BINS, "no_prior", "unknown"),
    "same_amount": ("seen", "different", "no_prior", "unknown"),
}


@dataclass(frozen=True, slots=True)
class _At:
    """One row at one `k`. Every value is false when the row has fewer than `k` neighbours."""

    support: bool
    hit: bool
    vote: bool
    same: int  # neighbours of the reference category


@dataclass(frozen=True, slots=True)
class _Found:
    """What one test row adds to the pooled counts. It holds no text."""

    groups: dict[str, str]  # family -> cohort
    at: dict[int, _At]
    majority: bool
    top: float | None
    margin: float | None
    first: str  # of the top neighbour: right, wrong or none
    described: frozenset[str]  # the descriptors the row has


@dataclass(frozen=True, slots=True)
class _Payee:
    """The earlier rows of one payee key in one window."""

    last_day: date | None
    amounts: frozenset[tuple[str, int]]


def _invalid(message: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, message)


def _day(row: HistoryRow | EvaluationRow) -> date | None:
    value = row.context.get("day")
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        raise _invalid("A row has a day that is not an ISO date.") from None


def _amount(row: HistoryRow | EvaluationRow) -> tuple[str, int] | None:
    currency, amount = row.context.get("currency"), row.context.get("amount_minor")
    if not isinstance(currency, str) or not isinstance(amount, int):
        return None
    return currency, amount


def _features(row: HistoryRow | EvaluationRow) -> dict[str, str]:
    """The fixed descriptors of one row. A value stays in memory."""
    found = {
        name: str(row.context[name])
        for name in _PLAIN_FEATURES
        if row.context.get(name) not in (None, "")
    }
    if (money := _amount(row)) is not None:
        found["amount_size"] = f"{money[0]}:{len(str(abs(money[1])))}"  # digits, per currency
    if (day := _day(row)) is not None:
        found["weekday"] = str(day.weekday())
        found["day_of_month"] = str(min((day.day - 1) // 10, 2))
    return found


def _check(window: DiagnosticInputs, tested: set[str]) -> dict[str, HistoryRow]:
    """Refuse evidence that is not an earlier row of this window. Return the history by ID."""
    history = {row.row_id: row for row in window.history}
    ids = [row.row_id for row in window.evaluation]
    if len(history) != len(window.history) or len(set(ids)) != len(ids) or tested & set(ids):
        raise _invalid("Diagnostic row ids must be unique.")
    tested.update(ids)
    if not history.keys().isdisjoint(ids):
        raise _invalid("A test row is in its own history.")
    earlier = [day for row in window.history if (day := _day(row)) is not None]
    later = [day for row in window.evaluation if (day := _day(row)) is not None]
    if earlier and later and max(earlier) >= min(later):
        raise _invalid("A history row is not earlier than the test rows.")
    if window.neighbours is None:
        return history
    if not set(window.neighbours) <= set(ids):
        raise _invalid("A neighbour list does not belong to a test row.")
    for found in window.neighbours.values():
        names = [item.row_id for item in found]
        if len(set(names)) != len(names) or not set(names) <= history.keys():
            raise _invalid("A neighbour is not an earlier row of its window.")
        scores = [item.score for item in found]
        if not all(map(math.isfinite, scores)) or scores != sorted(scores, reverse=True):
            raise _invalid("Neighbours must be ordered best first.")
    return history


def _payees(history: Sequence[HistoryRow]) -> dict[str, _Payee]:
    grouped: dict[str, list[HistoryRow]] = {}
    for row in history:
        if row.key:
            grouped.setdefault(row.key, []).append(row)
    return {
        key: _Payee(
            last_day=max((day for row in rows if (day := _day(row)) is not None), default=None),
            amounts=frozenset(money for row in rows if (money := _amount(row)) is not None),
        )
        for key, rows in grouped.items()
    }


def _recurrence(row: EvaluationRow, payees: dict[str, _Payee]) -> dict[str, str]:
    right = "right" if row.original == row.reference else "wrong"
    prior = payees.get(row.key) if row.key else None
    payee = "no_key" if not row.key else "new" if prior is None else "seen"
    days = amount = "no_prior"
    if prior is not None:
        day, money = _day(row), _amount(row)
        days = amount = "unknown"
        if day is not None and prior.last_day is not None:
            days = _DAY_BINS[bisect_right(_DAY_EDGES, (day - prior.last_day).days)]
        if money is not None and prior.amounts:
            amount = "seen" if money in prior.amounts else "different"
    return {
        "payee": payee,
        "payee_by_original": f"{payee}_{right}",
        "days_since_payee": days,
        "same_amount": amount,
    }


def _vote(found: Sequence[tuple[float, int]], majority: int) -> int:
    """The weighted vote of the `neighbours` head; a tie goes to the lower category."""
    votes: dict[int, list[float]] = {}
    for score, category in found:
        votes.setdefault(category, []).append(max(score, 0.0))
    totals = {category: math.fsum(scores) for category, scores in votes.items()}
    if math.fsum(totals.values()) <= 0.0:
        return majority
    return min(totals, key=lambda category: (-totals[category], category))


def _found(
    row: EvaluationRow,
    near: Sequence[tuple[float, int]],
    majority: int | None,
    payees: dict[str, _Payee],
    described: frozenset[str],
) -> _Found:
    at: dict[int, _At] = {}
    for k in _KS:
        top = near[:k]
        if len(top) < k or majority is None:
            at[k] = _At(support=False, hit=False, vote=False, same=0)
            continue
        same = sum(category == row.reference for _, category in top)
        vote = _vote(top, majority) == row.reference
        at[k] = _At(support=True, hit=same > 0, vote=vote, same=same)
    mine = [score for score, category in near if category == row.reference]
    others = [score for score, category in near if category != row.reference]
    groups = {
        "all": "all",
        "route": "model" if row.model_routed else "lookup",
        "original": "right" if row.original == row.reference else "wrong",
        "reranked": "right" if row.reranked == row.reference else "wrong",
        **_recurrence(row, payees),
    }
    return _Found(
        groups=groups,
        at=at,
        majority=majority == row.reference,
        top=near[0][0] if near else None,
        margin=max(mine) - max(others) if mine and others else None,
        first="none" if not near else "right" if near[0][1] == row.reference else "wrong",
        described=described,
    )


def _histograms(
    cohorts: dict[str, list[float | None]], edges: tuple[float, ...], minimum: int
) -> dict[str, dict[str, object] | None]:
    """Mean and fixed bins per cohort, or none for the whole family when one cell is small."""
    values = {name: [v for v in found if v is not None] for name, found in cohorts.items()}
    bins: dict[str, list[int]] = {}
    for name, found in values.items():
        counts = Counter(bisect_right(edges, value) for value in found)
        bins[name] = [counts[index] for index in range(len(edges) + 1)]
    safe = all(is_publishable(n, minimum) for found in bins.values() for n in found) and all(
        safe_count(len(values[name]), len(cohorts[name]), minimum) is not None for name in cohorts
    )
    if not safe:
        return dict.fromkeys(cohorts)
    return {
        name: {
            "rows": len(found),
            "mean": round(math.fsum(found) / len(found), 4) if found else None,
            "bins": bins[name],
        }
        for name, found in values.items()
    }


def _apart(
    rows: Sequence[_Found],
    first: Callable[[_Found], bool],
    second: Callable[[_Found], bool],
    minimum: int,
) -> bool:
    """Neither set holds a small group that the other lacks."""
    pairs = Counter((first(row), second(row)) for row in rows)
    return all(is_publishable(pairs[pair], minimum) for pair in ((True, False), (False, True)))


def _family(cohorts: dict[str, list[_Found]], minimum: int) -> dict[str, object]:
    """One partition of the rows. A figure is published for all of its cohorts or for none.

    That keeps a small cohort from being the total less the others.
    """
    if not all(is_publishable(len(rows), minimum) for rows in cohorts.values()):
        return dict[str, object](dict.fromkeys(cohorts))
    out: dict[str, dict[str, object]] = {name: {"rows": len(r)} for name, r in cohorts.items()}

    def safe(counts: dict[str, int], totals: dict[str, int]) -> bool:
        return all(safe_count(counts[n], totals[n], minimum) is not None for n in cohorts)

    sizes = {name: len(rows) for name, rows in cohorts.items()}

    def apart(first: Callable[[_Found], bool], second: Callable[[_Found], bool]) -> bool:
        return all(_apart(rows, first, second, minimum) for rows in cohorts.values())

    supports: list[int] = []  # every `k` whose support is published
    hit_ks: list[int] = []
    for k in _KS:
        support = {n: sum(r.at[k].support for r in rows) for n, rows in cohorts.items()}
        hit = {n: sum(r.at[k].hit for r in rows) for n, rows in cohorts.items()}
        vote = {n: sum(r.at[k].vote for r in rows) for n, rows in cohorts.items()}
        # The change from a published `k` is a group of rows too.
        supported = safe(support, sizes) and all(
            apart(lambda r: r.at[k].support, lambda r: r.at[old].support)  # noqa: B023 - used now
            for old in supports
        )
        hits = (
            supported
            and safe(hit, support)
            and all(
                apart(lambda r: r.at[k].hit, lambda r: r.at[old].hit)  # noqa: B023 - used now
                for old in hit_ks
            )
        )
        votes = (
            supported
            and safe(vote, support)
            and (not hits or apart(lambda r: r.at[k].hit, lambda r: r.at[k].vote))  # noqa: B023
        )
        if supported:
            supports.append(k)
        if hits:
            hit_ks.append(k)
        for name, rows in cohorts.items():
            same = sum(r.at[k].same for r in rows)
            out[name][f"k_{k}"] = {
                "support": support[name] if supported else None,
                "hit": hit[name] if hits else None,
                "agreement": (
                    round(same / (support[name] * k), 6) if hits and support[name] else None
                ),
                "vote_correct": vote[name] if votes else None,
            }
    majority = {n: sum(r.majority for r in rows) for n, rows in cohorts.items()}
    similarity = _histograms(
        {n: [r.top for r in rows] for n, rows in cohorts.items()}, _SCORE_EDGES, minimum
    )
    margin = _histograms(
        {n: [r.margin for r in rows] for n, rows in cohorts.items()}, _MARGIN_EDGES, minimum
    )
    # The margin rows are a part of the rows with neighbours and of each supported `k`.
    nested = apart(lambda r: r.margin is not None, lambda r: r.top is not None) and all(
        apart(lambda r: r.margin is not None, lambda r: r.at[k].support)  # noqa: B023 - used now
        for k in supports
    )
    if not nested:
        margin = dict.fromkeys(cohorts)
    known = safe(majority, sizes)
    for name in cohorts:
        out[name]["majority_correct"] = majority[name] if known else None
        out[name]["similarity"] = similarity[name]
        out[name]["margin"] = margin[name]
    return dict(out)


def _nmi(pairs: Sequence[tuple[str, int]]) -> float:
    """Mutual information of value and category over the geometric mean of their entropies."""
    total = len(pairs)
    values = Counter(value for value, _ in pairs)
    categories = Counter(category for _, category in pairs)

    def entropy(counts: Sequence[int]) -> float:
        return -math.fsum(n / total * math.log(n / total) for n in counts)

    spread = entropy(sorted(values.values())) * entropy(sorted(categories.values()))
    if spread <= 0.0:
        return 0.0
    shared = math.fsum(
        n / total * math.log(n * total / (values[value] * categories[category]))
        for (value, category), n in sorted(Counter(pairs).items())
    )
    return shared / math.sqrt(spread)


@dataclass(frozen=True, slots=True)
class _Window:
    """One checked window and the descriptors of its rows."""

    inputs: DiagnosticInputs
    history: dict[str, HistoryRow]
    earlier: dict[str, dict[str, str]]  # history row ID -> descriptors
    tested: dict[str, dict[str, str]]  # test row ID -> descriptors


def _withhold_nested(
    found: Sequence[_Found], cohorts: dict[str, dict[str, object]], minimum: int
) -> None:
    """Withhold a split with a cohort that holds an earlier one plus only a small group."""
    kept: list[set[int]] = []
    for family, figures in cohorts.items():
        mine = [
            {i for i, row in enumerate(found) if row.groups[family] == name}
            for name, value in figures.items()
            if value is not None
        ]
        gaps = (new ^ old for new in mine for old in kept if new <= old or old <= new)
        if any(
            not is_publishable(n, minimum)
            for gap in gaps
            for n in (len(gap), *Counter(found[i].first for i in gap).values())
        ):
            cohorts[family] = dict[str, object](dict.fromkeys(figures))
        else:
            kept.extend(mine)


def _shown(
    found: Sequence[_Found], cohorts: dict[str, dict[str, object]], minimum: int
) -> dict[str, tuple[bool, bool]]:
    """For each descriptor: may its coverage be shown, and may its paired outcomes?

    It is checked against all rows, every published cohort and the descriptors already shown.
    """
    published: list[Callable[[_Found], bool]] = [
        lambda r, family=family, name=name: r.groups[family] == name
        for family, names in cohorts.items()
        for name, figures in names.items()
        if figures is not None
    ]
    kept: list[str] = []
    out: dict[str, tuple[bool, bool]] = {}
    for feature in _FEATURES:
        lacking = [r for r in found if feature not in r.described]
        # Rows that another published set holds and this one does not, and the reverse.
        gaps = [lacking, *([r for r in lacking if holds(r)] for holds in published)]
        for other in kept:
            gaps.append([r for r in lacking if other in r.described])
            gaps.append([r for r in found if feature in r.described and other not in r.described])
        coverage = safe_count(len(found) - len(lacking), len(found), minimum) is not None and all(
            is_publishable(len(gap), minimum) for gap in gaps
        )
        outcomes = coverage and all(
            is_publishable(n, minimum)
            for gap in gaps
            for n in Counter(r.first for r in gap).values()
        )
        out[feature] = (coverage, outcomes)
        if coverage:
            kept.append(feature)
    return out


def _context(
    name: str, windows: Sequence[_Window], shown: tuple[bool, bool], minimum: int
) -> dict[str, object]:
    """One descriptor: its coverage, its association and what preferring its value changes."""
    coverage, outcomes = shown
    if not coverage:
        return dict[str, object](
            dict.fromkeys(("evaluation_rows", "mean_values", "nmi", "paired_hit_1"))
        )
    total = available = 0
    associated = True
    weighted: list[tuple[int, float, int]] = []  # history rows, NMI, distinct values
    paired: Counter[str] = Counter()
    matched = 0
    for window in windows:
        history = window.history
        known = {row_id: found.get(name) for row_id, found in window.earlier.items()}
        pairs = [(v, history[i].category) for i, v in known.items() if v is not None]
        associated &= is_publishable(len(history) - len(pairs), minimum)
        if len(pairs) >= minimum:
            weighted.append((len(pairs), _nmi(pairs), len({v for v, _ in pairs})))
        for row in window.inputs.evaluation:
            total += 1
            value = window.tested[row.row_id].get(name)
            if value is None:
                continue
            available += 1
            near = (window.inputs.neighbours or {}).get(row.row_id, ())
            if not near:
                continue
            same = next((item for item in near if known[item.row_id] == value), None)
            matched += same is not None
            before = history[near[0].row_id].category == row.reference
            after = history[(same or near[0]).row_id].category == row.reference
            paired[_PAIRED[(0 if after else 2) if before else (1 if after else 3)]] += 1
    rows = sum(paired.values())
    unchanged = matched - paired["gained"] - paired["lost"]
    safe = (
        outcomes
        and safe_count(rows, available, minimum) is not None
        and safe_count(matched, rows, minimum) is not None
        and all(is_publishable(n, minimum) for n in (unchanged, *(paired[c] for c in _PAIRED)))
    )
    weight = sum(n for n, _, _ in weighted) if associated else 0
    table: dict[str, int] = {"rows": rows, "matched": matched}
    table.update({cell: paired[cell] for cell in _PAIRED})
    return {
        "evaluation_rows": available,
        "mean_values": (
            round(sum(n * values for n, _, values in weighted) / weight, 2) if weight else None
        ),
        "nmi": (
            round(math.fsum(n * score for n, score, _ in weighted) / weight, 6) if weight else None
        ),
        "paired_hit_1": table if safe else None,
    }


def analyze_windows(windows: Sequence[DiagnosticInputs], *, min_group: int) -> DiagnosticSection:
    """Pool the windows, then suppress. The masks hold row IDs and must not be written."""
    if min_group < 2:  # noqa: PLR2004 - a group of one is a row
        raise _invalid("min_group must be at least 2.")
    tested: set[str] = set()
    checked: list[_Window] = []
    for inputs in windows:
        history = _check(inputs, tested)
        earlier = {row_id: _features(row) for row_id, row in history.items()}
        described = {row.row_id: _features(row) for row in inputs.evaluation}
        checked.append(_Window(inputs, history, earlier, described))
    found: list[_Found] = []
    masks: dict[str, set[str]] = {
        f"neighbour_{kind}_{arm}": set()
        for kind in ("rescue", "regression")
        for arm in ("original", "reranked")
    }
    for window in checked:
        history = window.history
        payees = _payees(window.inputs.history)
        counts = Counter(row.category for row in window.inputs.history)
        majority = min(counts, key=lambda c: (-counts[c], c)) if counts else None
        for row in window.inputs.evaluation:
            items: Sequence[Neighbour] = (window.inputs.neighbours or {}).get(row.row_id, ())
            near = [(item.score, history[item.row_id].category) for item in items]
            described = frozenset(window.tested[row.row_id])
            result = _found(row, near, majority, payees, described)
            found.append(result)
            if not result.at[_MASK_K].support:
                continue
            voted = result.at[_MASK_K].vote
            for arm, label in (("original", row.original), ("reranked", row.reranked)):
                if voted != (label == row.reference):
                    kind = "rescue" if voted else "regression"
                    masks[f"neighbour_{kind}_{arm}"].add(row.row_id)
    cohorts: dict[str, dict[str, object]] = {
        family: _family(
            {name: [r for r in found if r.groups[family] == name] for name in names}, min_group
        )
        for family, names in _FAMILIES.items()
    }
    _withhold_nested(found, cohorts, min_group)
    shown = _shown(found, cohorts, min_group)
    return DiagnosticSection(
        aggregates={
            "min_group": min_group,
            "windows": len(windows),
            "inference": bool(windows) and all(w.neighbours is not None for w in windows),
            "cohorts": cohorts,
            "context": {
                name: _context(name, checked, shown[name], min_group) for name in _FEATURES
            },
        },
        masks={name: frozenset(ids) for name, ids in masks.items()},
    )


def analyze(inputs: DiagnosticInputs, *, min_group: int) -> DiagnosticSection:
    """One window."""
    return analyze_windows((inputs,), min_group=min_group)
