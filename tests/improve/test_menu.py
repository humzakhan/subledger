"""The menu file and the calls it gives."""

import pytest

from subledger.api.models import RunStartRequest
from subledger.improve.diagnose import diagnose
from subledger.improve.menu import load_menu, parse_menu
from tests.improve.support import facts


def test_req_018_09_every_call_validates() -> None:
    menu = load_menu()
    seen: set[str] = set()
    # One symptom at a time, so that no option is cut off by the limit of 5.
    for name, rule in menu.symptoms.items():
        for start in range(0, len(rule.options), 5):
            part = rule.model_copy(update={"options": rule.options[start : start + 5]})
            only = menu.model_copy(update={"symptoms": {name: part}})
            for option in diagnose(facts(), only).options:
                assert (option.call is not None) == (option.status == "available")
                if option.call is None:
                    assert option.reason
                    continue
                arguments = option.call["arguments"]
                assert isinstance(arguments, dict)
                if option.call["operation"] == "run.start":
                    RunStartRequest.model_validate(arguments)
                else:
                    assert option.call["operation"] == "replay.run"
                    assert "file" not in arguments
                seen.add(option.id)
    agent = {name for name, item in menu.options.items() if item.operation is not None}
    assert seen == agent
    with pytest.raises(ValueError, match="unknown parameter"):
        parse_menu(
            "version: 1\nsymptoms: {}\nfallback: []\noptions:\n  x:\n    summary: x\n"
            "    who: agent\n    cost: minutes_cpu\n    operation: run.start\n"
            "    params: {nope: 1}\n"
        )


def test_req_018_09_the_lookup_needs_a_ladder_model() -> None:
    """REQ-018-09: `run start --rung` takes a ladder method only, so a run of a pipeline or of
    baselines is not offered a call that names its model."""
    menu = load_menu()
    # One symptom with one option, so that the limit of 5 cuts nothing off.
    rule = menu.symptoms["new_values_held"].model_copy(update={"options": ["lookup_first"]})
    only = menu.model_copy(update={"symptoms": {"new_values_held": rule}})
    offered = diagnose(facts(), only).options[0]
    assert (offered.id, offered.status) == ("lookup_first", "available")
    held = diagnose(facts(model="chain", ladder_model=False), only).options[0]
    assert (held.id, held.status, held.call) == ("lookup_first", "blocked", None)
