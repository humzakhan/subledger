"""The symptoms of dev rows. All data is synthetic."""

from subledger.improve.diagnose import diagnose
from subledger.improve.menu import load_menu
from subledger.improve.symptoms import DevRow, find_symptoms
from tests.improve.support import facts


def test_req_018_06_small_groups_are_not_given_back() -> None:
    """REQ-018-06: 40 held rows, of which 37 have a new key, would give back 3 old ones."""
    dev = [
        *(DevRow(f"new {i}", "a", "a", filed=False) for i in range(37)),
        *(DevRow("old", "a", "b", filed=False) for _ in range(3)),
    ]
    found = find_symptoms(load_menu(), dev, frozenset({"old"}), {"a": 100}, plateau=False)
    measured = {item.id: item.measured for item in found}["new_values_held"]
    assert measured == {"rows": 37}
    # A plateau counts every held row, so it is the total that would give the 3 back.
    stuck = find_symptoms(load_menu(), dev, frozenset({"old"}), {"a": 100}, plateau=True)
    plateau = {item.id: item for item in stuck}["settings_used_up"]
    assert (plateau.measured, plateau.rows_at_stake) == ({"rows": "not shown"}, 0)
    assert not any(40 in [item.rows_at_stake, *item.measured.values()] for item in stuck)
    few = find_symptoms(load_menu(), dev[37:], frozenset(), {"a": 100}, plateau=True)
    assert [item.measured["rows"] for item in few] == ["fewer than 5"]


def test_req_018_07_same_facts_same_result() -> None:
    """REQ-018-07: the order of the dev rows changes nothing."""
    first = facts()
    again = facts(dev=list(reversed(first.dev)))
    assert diagnose(first).model_dump_json() == diagnose(again).model_dump_json()
