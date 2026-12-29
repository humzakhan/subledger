"""REQ-007-47 and REQ-007-48. SYNTHETIC: every row and answer here is made up."""

import ast
from collections.abc import Callable
from pathlib import Path

import pytest

from subledger.core.errors import ErrorCode, OpFailure, SubledgerError
from subledger.scoring.compare import Comparison, ReferenceAnswer, eval_compare
from subledger.storage import ProtectedStore
from subledger.storage.records import HoldoutRow
from tests.scoring.conftest import LABELS, TASK, Bench

SOURCE = Path(__file__).resolve().parents[2] / "src" / "subledger"


def _answers(bench: Bench, *, filed: int, right: int) -> dict[str, ReferenceAnswer]:
    """The other model files the first `filed` rows and is right on the first `right`."""
    return {
        row.row_id: ReferenceAnswer(str(row.label["category"]) if i < right else None, i < filed)
        for i, row in enumerate(bench.rows)
    }


def _compare(bench: Bench, answers: dict[str, ReferenceAnswer]) -> Comparison:
    return eval_compare(bench.project, TASK, bench.run_id, "holdout", answers)


def test_req_007_47_beats_reference_rule(make_bench: Callable[..., Bench]) -> None:
    """REQ-007-47: exact counts for both models, a paired difference, repeat and new payees, and
    a win only for more filed rows with no lower accuracy among them. The run is right on 108 of
    the 120 rows it files."""
    bench = make_bench()
    bench.evaluate()
    won = _compare(bench, _answers(bench, filed=100, right=90))  # 90% of fewer rows
    assert won.beats_reference
    assert (won.all_rows.candidate.accuracy_when_filed.num, won.all_rows.n_rows) == (108, 120)
    assert won.all_rows.reference.coverage.num == 100
    assert won.all_rows.reference.accuracy_when_filed.num == 90
    assert won.difference.versus == "reference"
    assert won.difference.reviews_saved_per_100.value == pytest.approx(100 * 20 / 120)
    assert won.by_payee is not None
    assert [won.by_payee[name].n_rows for name in ("repeat", "new")] == [60, 60]

    assert not _compare(bench, _answers(bench, filed=100, right=91)).beats_reference
    assert not _compare(bench, _answers(bench, filed=120, right=60)).beats_reference
    assert _compare(bench, _answers(bench, filed=0, right=0)).beats_reference


def test_req_007_47_a_changed_artifact_is_refused_uncharged(
    make_bench: Callable[..., Bench], monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-007-47 and REQ-009-15: the holdout comparison verifies the run's artifacts again. One
    changed since `eval run` is refused with no new charge and no stored answer read."""
    bench = make_bench()
    bench.evaluate()
    answers = _answers(bench, filed=100, right=90)
    decision = bench.run_dir / "artifacts" / "tfidf_logreg" / "decision.json"
    decision.write_bytes(decision.read_bytes() + b"\n")

    def no_read(*_: object) -> object:
        raise AssertionError("a stored answer was read")

    monkeypatch.setattr(ProtectedStore, "holdout_read_predictions", no_read)
    before = bench.evaluations()
    with pytest.raises(SubledgerError) as refused:
        _compare(bench, answers)
    assert refused.value.code is ErrorCode.E_VALIDATION
    assert refused.value.message == "artifact_hash_mismatch"
    assert bench.evaluations() == before


def test_req_007_48_comparison_guards(
    make_bench: Callable[..., Bench], monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-007-48: a holdout comparison needs the run's report, charges one evaluation before it
    reads a row, refuses an incomplete file and keeps totals only."""
    bench = make_bench(quota=3)
    answers = _answers(bench, filed=100, right=90)
    charged_at_read: list[int] = []
    read = ProtectedStore.holdout_read

    def watched(store: ProtectedStore, task: str) -> list[HoldoutRow]:
        charged_at_read.append(len(bench.evaluations()))
        return read(store, task)

    monkeypatch.setattr(ProtectedStore, "holdout_read", watched)
    with pytest.raises(SubledgerError) as early:
        _compare(bench, answers)
    assert charged_at_read == []
    assert early.value.code is ErrorCode.E_VALIDATION
    assert bench.evaluations() == []

    bench.evaluate()
    _compare(bench, answers)
    assert len(bench.evaluations()) == 2
    assert charged_at_read == [1, 2]  # `eval run`, then the comparison: each after its charge
    kept = (bench.run_dir / "comparison_holdout.json").read_text("utf-8")
    assert not [word for word in (*LABELS, "row_0", "vendor") if word in kept]
    assert bench.evaluate().data is not None  # the report is still the recorded one

    del answers[bench.rows[7].row_id]
    with pytest.raises(SubledgerError) as partial:
        _compare(bench, answers)
    assert partial.value.code is ErrorCode.E_VALIDATION
    assert bench.rows[7].row_id not in str(partial.value)
    with pytest.raises((SubledgerError, OpFailure)) as spent:
        _compare(bench, answers)
    assert isinstance(spent.value, SubledgerError)
    assert spent.value.code is ErrorCode.E_HOLDOUT_QUOTA
    assert charged_at_read == [1, 2, 3]  # a refused charge reads nothing

    guarded = {"holdout_read_predictions", "holdout_evidence"}
    users = {
        path.name
        for path in SOURCE.rglob("*.py")
        for node in ast.walk(ast.parse(path.read_text("utf-8")))
        if (isinstance(node, ast.Attribute) and node.attr in guarded)
        or (isinstance(node, ast.Name) and node.id in guarded)
        or (isinstance(node, ast.alias) and node.name in guarded)
    }
    assert users == {"evaluator.py", "compare.py"}
