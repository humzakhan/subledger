from fractions import Fraction

import pytest

from subledger.replay import WindowCounts, choose, settings_hash


def _months(earlier: tuple[int, int], latest: tuple[int, int]) -> list[WindowCounts]:
    """Eight months of 100 rows, each with `(filed, errors)`."""
    return [
        WindowCounts(month=f"2025-{m:02d}", n_rows=100, n_filed=filed, filed_errors=errors)
        for m in range(1, 9)
        for filed, errors in [earlier if m <= 5 else latest]
    ]


def test_choose_rule() -> None:
    limit = Fraction(1, 20)
    reference = _months((40, 2), (40, 2))
    good = _months((60, 3), (60, 3))
    fades = _months((70, 3), (30, 1))
    careless = _months((90, 9), (90, 9))

    won = choose({"ref": reference, "careless": careless, "good": good}, "ref", limit)
    assert (won.winner, won.reason) == ("good", "winner")
    assert won.verdicts[1].failures == ("accuracy_lower", "error_over_limit")

    lost = choose({"ref": reference, "good": good, "fades": fades}, "ref", limit)
    assert (lost.winner, lost.chosen, lost.reason) == (None, "fades", "confirmation_failed")
    assert lost.confirm_failures == ("not_more_filed",)

    none = choose({"ref": reference, "same": reference}, "ref", limit)
    assert (none.winner, none.chosen, none.reason) == (None, None, "no_candidate_qualified")

    fewer_errors = _months((60, 2), (60, 2))
    tie = {"ref": reference, "good": good, "better": fewer_errors, "twin": fewer_errors}
    assert choose(tie, "ref", limit).winner == "better"

    entry = {"name": "one", "seed": 1, "rung": "x"}
    assert settings_hash(entry) == settings_hash(entry | {"name": "two", "seed": 2})
    assert settings_hash(entry) != settings_hash(entry | {"rung": "y"})


_REF = _months((40, 2), (40, 2))
_GOOD = _months((60, 3), (60, 3))
# Files far more in two months and less in the other three of the five.
_UNEVEN = [
    WindowCounts(month=w.month, n_rows=100, n_filed=100 if i < 2 else 35, filed_errors=1)
    for i, w in enumerate(_REF)
]


@pytest.mark.parametrize(
    ("reference", "mine", "reason", "failures"),
    [
        (_REF, _UNEVEN, "no_candidate_qualified", ("too_few_good_months",)),
        (_REF, _GOOD[:7], "no_candidate_qualified", ("missing_months",)),
        (_REF[:7], _GOOD, "reference_incomplete", ()),
        (_REF[:4], _GOOD[:4], "reference_incomplete", ()),  # every entry stopped at one month
        (_REF, _GOOD * 3, "winner", ()),  # three seeds against one
    ],
)
def test_choose_incomplete_months(
    reference: list[WindowCounts], mine: list[WindowCounts], reason: str, failures: tuple[str, ...]
) -> None:
    planned = [w.month for w in _REF]
    candidates = {"ref": reference, "mine": mine}
    found = choose(candidates, "ref", Fraction(1, 20), planned=planned, wanted=8)
    assert (found.reason, found.verdicts[1].failures) == (reason, failures)
    assert found.choose_months == tuple(planned[:5])
    assert choose(candidates, "ref", Fraction(1, 20), planned=planned, wanted=9).reason == (
        "too_few_months"
    )
