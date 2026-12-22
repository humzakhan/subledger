"""The three counting baselines (SPEC-009 1.4). Integer counting, no sklearn.

Every input is a `(row, label)` pair from the train split. `labels` order breaks ties.
The returned dict is the content of the rung's JSON file.
"""

from collections.abc import Mapping, Sequence

from subledger.core import JsonValue

__all__ = ["TrainRow", "build_keyword_rules", "build_majority", "build_payee_lookup"]

type TrainRow = tuple[Mapping[str, JsonValue], str]


def build_majority(rows: Sequence[TrainRow], labels: Sequence[str]) -> dict[str, JsonValue]:
    """Return `{label, share_num, share_den}`."""
    raise NotImplementedError


def build_keyword_rules(
    rows: Sequence[TrainRow], labels: Sequence[str], text_fields: Sequence[str]
) -> dict[str, JsonValue]:
    """Return the content of `rules.json`."""
    raise NotImplementedError


def build_payee_lookup(
    rows: Sequence[TrainRow], labels: Sequence[str], payee_field: str
) -> dict[str, JsonValue]:
    """Return the content of `payee.json`."""
    raise NotImplementedError
