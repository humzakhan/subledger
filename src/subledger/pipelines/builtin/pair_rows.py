"""What a pair model reads: the one place that turns a pair into a model row."""

from collections.abc import Mapping

from subledger.core.types import JsonValue

__all__ = ["model_row", "pairs_of"]


def pairs_of(case: Mapping[str, JsonValue]) -> list[dict[str, JsonValue]]:
    """The pairs of one record of a `pairs@1` or `scores@1` table."""
    pairs = case["pairs"]
    assert isinstance(pairs, list)  # noqa: S101 - written by a pair block
    found = [item for item in pairs if isinstance(item, dict)]
    assert len(found) == len(pairs)  # noqa: S101 - written by a pair block
    return found


def model_row(item: Mapping[str, JsonValue]) -> dict[str, JsonValue]:
    """The query is the record the money left, the document the one it reached."""
    texts = (item["first_text"], item["second_text"])
    query, document = texts if item["first_is_out"] else texts[::-1]
    return {"query": query, "document": document, "features": item["features"]}
