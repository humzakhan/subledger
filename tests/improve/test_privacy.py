"""No row content in the result."""

from subledger.improve.diagnose import diagnose
from tests.improve.support import PLANTED, facts


def test_req_018_05_planted_row_text_never_appears() -> None:
    result = diagnose(facts())
    assert result.state == "below_target"
    assert result.symptoms
    text = result.model_dump_json()
    assert PLANTED not in text
    assert "ds_0000000000000000" not in "".join(s.model_dump_json() for s in result.symptoms)
