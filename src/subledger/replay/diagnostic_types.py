"""In-memory inputs and pooled outputs for local monthly replay diagnostics."""

from collections.abc import Mapping
from dataclasses import dataclass, field

type Answers = Mapping[str, tuple[int, bool]]  # row ID to a saved category and filing


@dataclass(frozen=True, slots=True)
class HistoryRow:
    row_id: str
    text: str
    category: int
    context: Mapping[str, str | int] = field(default_factory=dict[str, str | int])
    key: str = ""
    merchant: str = ""


@dataclass(frozen=True, slots=True)
class EvaluationRow:
    row_id: str
    text: str
    reference: int
    original: int
    reranked: int
    model_routed: bool
    original_score: float | None = None
    reranked_score: float | None = None
    context: Mapping[str, str | int] = field(default_factory=dict[str, str | int])
    key: str = ""
    merchant: str = ""
    original_filed: bool = False
    reranked_filed: bool = False
    shortlist_hit: bool | None = None
    rerank_fitted: bool = False
    reranked_threshold: float | None = None


@dataclass(frozen=True, slots=True)
class Neighbour:
    row_id: str
    score: float


@dataclass(frozen=True, slots=True)
class RerankFitCounts:
    status: str
    top1_right: int
    top1_wrong: int
    outside: int


@dataclass(frozen=True, slots=True)
class DiagnosticInputs:
    history: tuple[HistoryRow, ...]
    evaluation: tuple[EvaluationRow, ...]
    neighbours: Mapping[str, tuple[Neighbour, ...]] | None = None
    rerank_fit: RerankFitCounts | None = None


@dataclass(frozen=True, slots=True)
class DiagnosticSection:
    aggregates: dict[str, object]
    masks: Mapping[str, frozenset[str]]


def is_publishable(count: int, minimum: int) -> bool:
    return count == 0 or count >= minimum


def safe_count(count: int, total: int, minimum: int) -> int | None:
    """Suppress a count if it or its complement is positive and below the floor."""
    if is_publishable(count, minimum) and is_publishable(total - count, minimum):
        return count
    return None
