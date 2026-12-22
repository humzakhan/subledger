"""REQ-008-04: reserve_amount uses integer arithmetic, a 30 percent minimum buffer, no negatives."""

import pytest

from subledger.core import ErrorCode, SubledgerError
from subledger.jobs.budget import reserve_amount


def test_req_008_04_reserve_vectors() -> None:
    """REQ-008-04: the vectors of SPEC-008 section 1.3, and E_VALIDATION for bad input."""
    vectors = {0: 0, 1: 2, 7: 10, 10: 13, 100: 130, 333: 433}
    for quote, reserve in vectors.items():
        assert reserve_amount(quote) == reserve
    assert reserve_amount(100, 50) == 150
    assert reserve_amount(10**18) == 13 * 10**17  # exact: no float rounding

    with pytest.raises(SubledgerError) as low_buffer:
        reserve_amount(100, 29)
    assert low_buffer.value.code is ErrorCode.E_VALIDATION
    with pytest.raises(SubledgerError) as negative_quote:
        reserve_amount(-1)
    assert negative_quote.value.code is ErrorCode.E_VALIDATION
