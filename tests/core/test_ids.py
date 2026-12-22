"""REQ-002-15: canonical JSON, content IDs and their refusals."""

import pytest

from subledger.core import ErrorCode, SubledgerError, canonical_json, content_id, sha256_bytes


def test_req_002_15_content_id_vectors() -> None:
    """REQ-002-15: key order does not matter, vectors match, NaN and absolute paths are refused."""
    assert canonical_json({"b": 1, "a": 2}) == canonical_json({"a": 2, "b": 1}) == b'{"a":2,"b":1}'
    assert canonical_json({"name": "caf\u00e9"}) == '{"name":"caf\u00e9"}'.encode()

    assert content_id("x", {"b": [1, 2], "a": 1}) == "x_8baa73198470c7bb"
    assert content_id("t", {"name": "x"}) == "t_0229d37e33daae14"
    assert sha256_bytes(b"")[:16] == "e3b0c44298fc1c14"

    bad_values = [
        {"v": float("nan")},
        {"outer": [{"v": float("inf")}]},
        {"path": "/home/user/x"},
        {"input_path": "C:\\data\\x"},
        {"nested": {"run_path": "/var/run/x"}},
    ]
    for value in bad_values:
        with pytest.raises(SubledgerError) as raised:
            content_id("x", value)
        assert raised.value.code is ErrorCode.E_VALIDATION

    # A relative path and an absolute-looking string under another key are allowed.
    assert content_id("x", {"path": "data/rows.parquet", "note": "/not/a/path/key"})
