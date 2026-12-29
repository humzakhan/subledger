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
