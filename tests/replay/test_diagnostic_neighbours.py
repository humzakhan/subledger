"""Synthetic fixtures for the neighbour and context replay diagnostics."""

import json
from dataclasses import replace

import pytest

from subledger.core import ErrorCode, SubledgerError
from subledger.replay.diagnostic_neighbours import analyze, analyze_windows
from subledger.replay.diagnostic_types import (
    DiagnosticInputs,
    EvaluationRow,
    HistoryRow,
    Neighbour,
)


def _history(number: int, category: int) -> HistoryRow:
    direction = "debit" if category == 0 else "credit"
    return HistoryRow(
        row_id=f"hist-{number}",
        text="private history",
        category=category,
        context={"day": f"2025-01-0{number}", "direction": direction, "currency": "USD",
                 "amount_minor": 100 * number},
        key="private alpha",
    )  # fmt: skip


def _evaluation(row_id: str, *, key: str, direction: str, reference: int) -> EvaluationRow:
    return EvaluationRow(
        row_id=row_id,
        text="private query",
        reference=reference,
        original=0,
        reranked=reference,
        model_routed=True,
        context={"day": "2025-03-05", "direction": direction, "currency": "USD",
                 "amount_minor": 100},
        key=key,
    )  # fmt: skip


def _neighbours(*found: tuple[int, float]) -> tuple[Neighbour, ...]:
    return tuple(Neighbour(f"hist-{number}", score) for number, score in found)


def _window(name: str) -> DiagnosticInputs:
    """Six earlier rows, one new payee the base gets wrong and one seen payee it gets right."""
    wrong = _evaluation(f"wrong-{name}", key="private new", direction="credit", reference=1)
    right = _evaluation(f"right-{name}", key="private alpha", direction="debit", reference=0)
    return DiagnosticInputs(
        history=tuple(_history(number, int(number > 3)) for number in range(1, 7)),
        evaluation=(wrong, right),
        neighbours={
            wrong.row_id: _neighbours((1, 0.9), (4, 0.8), (5, 0.7), (2, 0.2), (3, 0.1)),
            right.row_id: _neighbours((2, 0.95), (3, 0.9), (6, 0.5), (4, 0.4), (5, 0.3)),
        },
    )


def _groups(*groups: tuple[int, dict[str, str], int, int]) -> DiagnosticInputs:
    """Test rows as `(count, context, neighbours, reference)` over five earlier rows."""
    history = tuple(
        HistoryRow(f"h{n}", "private", int(n > 3), {"direction": "in", "currency": "USD"})
        for n in range(1, 6)
    )
    rows: list[EvaluationRow] = []
    near: dict[str, tuple[Neighbour, ...]] = {}
    for count, context, neighbours, reference in groups:
        for _ in range(count):
            name = f"t{len(rows)}"
            rows.append(EvaluationRow(name, "private", reference, 0, 0, True, context=context))
            near[name] = tuple(Neighbour(f"h{n}", 1 - n / 10) for n in range(1, neighbours + 1))
    return DiagnosticInputs(history, tuple(rows), near)


def _published(*groups: tuple[int, dict[str, str], int, int]) -> tuple[dict, dict]:
    found = analyze(_groups(*groups), min_group=5).aggregates
    return found["cohorts"]["all"]["all"], found["context"]


def _refused(inputs: DiagnosticInputs) -> None:
    with pytest.raises(SubledgerError) as caught:
        analyze(inputs, min_group=2)
    assert caught.value.code is ErrorCode.E_VALIDATION
    assert "private" not in str(caught.value)
    assert "hist-" not in str(caught.value)


def _no_small_differences() -> None:
    """No two figures may differ by a group below the floor."""
    both = {"direction": "in", "currency": "USD"}
    hidden = {"evaluation_rows": None, "mean_values": None, "nmi": None, "paired_hit_1": None}
    # one row lacks the value: its paired table would count the other 49
    _, context = _published((49, both, 1, 0), (1, {}, 1, 0))
    assert context["direction"] == hidden
    # one row has no neighbour: the paired rows would be one short of the covered rows
    _, context = _published((49, both, 1, 0), (1, both, 0, 0))
    assert context["direction"]["paired_hit_1"] is None
    # one of the five rows without the value is wrong: the paired outcomes would show it
    _, context = _published((45, both, 1, 0), (4, {}, 1, 0), (1, {}, 1, 1))
    assert context["direction"]["evaluation_rows"] == 45
    assert context["direction"]["paired_hit_1"] is None
    # two descriptors that differ by one row are not both shown
    _, context = _published((44, both, 1, 0), (1, {"direction": "in"}, 1, 0), (5, {}, 1, 0))
    assert context["currency"]["evaluation_rows"] == 44
    assert context["direction"] == hidden
    # one row has fewer than five neighbours: nor may k or the margin count show it
    every, _ = _published((54, both, 5, 0), (1, both, 1, 0), (5, both, 0, 0))
    assert every["k_1"]["support"] == 55
    assert every["k_5"] == {"support": None, "hit": None, "agreement": None, "vote_correct": None}
    assert every["margin"] is None
    # the reranker changes one row, so the two arms may not both be split
    arms = _groups((44, both, 1, 0), (6, both, 1, 1))
    fixed = replace(arms.evaluation[-1], reranked=1)
    arms = replace(arms, evaluation=(*arms.evaluation[:-1], fixed))
    split = analyze(arms, min_group=5).aggregates["cohorts"]
    assert split["original"]["right"]["rows"] == 44
    assert split["reranked"] == {"right": None, "wrong": None}


def test_req_016_35_uses_only_historical_neighbours() -> None:
    """Neighbour and context diagnostics MUST use only earlier window train rows, with optional
    frozen local inference and pooled, suppressed counts."""
    first, second = _window("a"), _window("b")

    section = analyze_windows((first, second), min_group=2)

    cohorts = section.aggregates["cohorts"]
    assert isinstance(cohorts, dict)
    every = cohorts["all"]["all"]
    assert every["rows"] == 4
    assert every["k_1"] == {"support": 4, "hit": 2, "agreement": 0.5, "vote_correct": 2}
    assert every["k_5"] == {"support": 4, "hit": 4, "agreement": 0.4, "vote_correct": 4}
    assert every["k_10"] == {"support": 0, "hit": 0, "agreement": None, "vote_correct": 0}
    assert every["majority_correct"] == 2
    assert cohorts["original"]["right"]["k_1"]["hit"] == 2
    assert cohorts["original"]["wrong"]["k_1"]["hit"] == 0
    assert cohorts["payee_by_original"]["new_wrong"]["k_5"]["vote_correct"] == 2
    assert cohorts["original"]["right"]["similarity"]["mean"] == 0.95
    assert sum(cohorts["original"]["right"]["similarity"]["bins"]) == 2
    assert section.masks["neighbour_rescue_original"] == {"wrong-a", "wrong-b"}
    assert section.masks["neighbour_regression_original"] == frozenset()
    context = section.aggregates["context"]
    assert isinstance(context, dict)
    assert context["direction"]["evaluation_rows"] == 4
    assert context["direction"]["nmi"] == 1.0
    assert context["direction"]["paired_hit_1"] == {
        "rows": 4, "matched": 4, "both": 2, "gained": 2, "lost": 0, "neither": 0
    }  # fmt: skip
    assert context["account_type"]["evaluation_rows"] == 0
    published = json.dumps(section.aggregates)
    for token in ("private", "USD", "debit", "credit", "2025", "hist-", "wrong-a"):
        assert token not in published

    # One lookup row is a small group, so both routes are withheld and the total stays.
    lone = replace(first.evaluation[0], row_id="lone", model_routed=False)
    third = DiagnosticInputs(first.history, (lone,), {"lone": first.neighbours["wrong-a"]})
    pooled = analyze_windows((first, second, third), min_group=2).aggregates["cohorts"]
    assert isinstance(pooled, dict)
    assert pooled["all"]["all"]["rows"] == 5
    assert pooled["route"] == {"model": None, "lookup": None}

    query = first.evaluation[0]
    for bad in (
        # not a history row of this window: it may belong to a later one
        replace(first, neighbours={query.row_id: (Neighbour("hist-9", 0.5),)}),
        replace(first, history=(*first.history, replace(first.history[0], row_id=query.row_id))),
        # a history row that is not earlier than the test row
        replace(
            first,
            history=(replace(first.history[0], context={"day": "2025-03-05"}), *first.history[1:]),
        ),
    ):
        _refused(bad)
    _no_small_differences()
