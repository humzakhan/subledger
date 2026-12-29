"""The Match accept rule and threshold (SPEC-007 section 1.2a). All data is synthetic."""

import pytest
from pydantic import JsonValue

from subledger.backends.links import (
    LinkCase,
    LinkOutput,
    accept_links,
    parse_link_output,
    select_link_threshold,
)
from subledger.core.errors import ErrorCode, SubledgerError

RECORDS = ["rec_a", "rec_b", "rec_c", "rec_d", "rec_e", "rec_f"]


def _refusal(raw: dict[str, JsonValue]) -> SubledgerError:
    try:
        parse_link_output(raw, RECORDS)
    except SubledgerError as error:
        return error
    raise AssertionError(f"accepted: {raw}")


def test_req_007_48_accept_and_threshold() -> None:
    """REQ-007-48: one accept rule, and the lowest dev confidence that meets the limit."""
    output = parse_link_output(
        {
            "links": [["rec_b", "rec_a"], ["rec_c", "rec_d"], ["rec_e", "rec_f"]],
            "confidences": [0.8, 0.79, 0],
        },
        RECORDS,
    )
    decision = accept_links(output, 0.8)
    assert decision.accepted == (("rec_a", "rec_b"),)  # ties are inclusive
    assert decision.review == (("rec_c", "rec_d"), ("rec_e", "rec_f"))
    # Confidence 0 always means "a person must look"; no threshold accepts nothing.
    assert accept_links(output, 0.0).review == (("rec_e", "rec_f"),)
    assert accept_links(output, None).accepted == ()

    # Any other output fails with no record id in the message and no chained cause.
    faults: list[dict[str, JsonValue]] = [
        {"links": [["rec_a", "rec_b"]], "confidences": []},
        {"links": [["rec_a", "rec_a"]], "confidences": [0.5]},
        {"links": [["rec_a", "rec_b"], ["rec_b", "rec_a"]], "confidences": [0.5, 0.5]},
        {"links": [["rec_a", "rec_z"]], "confidences": [0.5]},
        {"links": [["rec_a", "rec_b", "rec_c"]], "confidences": [0.5]},
        {"links": [["rec_a", "rec_b"]], "confidences": [float("nan")]},
        {"links": [["rec_a", "rec_b"]], "confidences": [True]},
        {"links": [], "confidences": [], "candidates": [["rec_a", "rec_z"]]},
        {"links": [], "confidences": [], "label": "rec_a"},
        {"confidences": []},
    ]
    for raw in faults:
        error = _refusal(raw)
        assert (error.code, error.__cause__) == (ErrorCode.E_INTERNAL, None)
        assert "rec_" not in error.message

    # Units {a,b}, {c,d}, {e,f}; c-d is wrong. Precision is 1/1, then 1/2, then 2/3.
    case = LinkCase(
        "case",
        truth=[("rec_a", "rec_b"), ("rec_e", "rec_f")],
        units=[["rec_a", "rec_b"], ["rec_c", "rec_d"], ["rec_e", "rec_f"]],
    )
    scored = LinkOutput(
        links=(("rec_a", "rec_b"), ("rec_c", "rec_d"), ("rec_e", "rec_f"), ("rec_a", "rec_c")),
        confidences=(0.9, 0.8, 0.7, 0.0),
    )
    dev = [(case, scored)]
    assert select_link_threshold(dev, "0.4") == 0.7  # the cut at 0.8 fails, a lower one passes
    assert select_link_threshold(dev, "0.1") == 0.9
    wrong = LinkOutput(links=(("rec_c", "rec_d"),), confidences=(0.9,))
    assert select_link_threshold([(case, wrong)], "0.4") is None
    assert select_link_threshold([], "0.4") is None

    # Overlapping units and a repeated case id are refused, as the scorer refuses them.
    overlap = LinkCase("other", truth=[], units=[["rec_a", "rec_b"], ["rec_b", "rec_c"]])
    empty = LinkOutput(links=(), confidences=())
    for broken in ([(overlap, empty)], [(case, scored), (case, scored)]):
        with pytest.raises(SubledgerError) as caught:
            select_link_threshold(broken, "0.4")
        assert caught.value.code is ErrorCode.E_INTERNAL
