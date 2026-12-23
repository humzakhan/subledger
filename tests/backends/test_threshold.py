import pytest
from conftest import METHODS

from subledger.backends import DECISION_FILE, decide, load_decision, select_threshold
from subledger.backends.conformance import WORKER_GROUP

pytestmark = pytest.mark.xdist_group(WORKER_GROUP)


def test_req_009_31_select_threshold_and_decide(bench, sklearn_extra) -> None:
    """REQ-009-31: the lowest qualifying dev confidence; `decide` uses `>=`, never with None."""
    # all-equal confidences
    assert select_threshold([(0.5, True)] * 9 + [(0.5, False)], "0.1") == 0.5
    assert select_threshold([(0.5, True)] * 8 + [(0.5, False)] * 2, "0.1") is None
    # shifted confidences move the threshold with them
    rows = [(0.2, False), (0.4, True), (0.6, True)]
    assert select_threshold(rows, "0.1") == 0.4
    assert select_threshold([(c + 0.25, ok) for c, ok in rows], "0.1") == 0.4 + 0.25
    # ties are accepted or refused together
    assert select_threshold([(0.9, True), (0.8, True), (0.8, False)], "0.1") == 0.9
    assert select_threshold([(0.9, True), (0.8, True), (0.8, False)], "0.34") == 0.8
    # no dev row, or nothing qualifies
    assert select_threshold([], "0.1") is None
    assert select_threshold([(0.9, False)], "0.1") is None

    assert decide(0.7, 0.7)
    assert not decide(0.69, 0.7)
    assert not decide(1.0, None)

    for method in METHODS:
        _, dest, manifest = bench.run(method)
        assert DECISION_FILE in {entry.path for entry in manifest.files}
        decision = load_decision(dest)
        assert decision.n_dev == 4
        assert decision.max_accepted_error == "0.1"
