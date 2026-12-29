"""Limits of the YAML reader."""

import pytest

from subledger.taskspec.yamlread import read_yaml


def test_req_015_34_nesting_is_bounded() -> None:
    """REQ-015-34: a document nested deeper than 32 is refused while its events are read."""
    assert read_yaml("[" * 32 + "]" * 32)[1] == []
    for text in ("[" * 33 + "]" * 33, "[" * 20_000):
        with pytest.raises(ValueError, match="nested too deeply"):
            read_yaml(text)


def test_req_015_34_returned_duplicates_are_bounded() -> None:
    """REQ-015-34: at most 50 duplicate keys are returned."""
    assert len(read_yaml("a: 1\n" * 90)[1]) == 50
