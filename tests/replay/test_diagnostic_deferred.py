"""Synthetic acceptance tests for the deferred rows of the category evidence replay."""

import json
from collections.abc import Sequence

import pytest

from subledger.replay.diagnostic_deferred import deferred_report
from subledger.replay.diagnostic_types import DiagnosticInputs, EvaluationRow, HistoryRow
from subledger.replay.errors import ReplayError
from subledger.storage.project import Project
from tests.cli.conftest import LockedProject
from tests.replay.test_experiment import stand_in_backends, write_arms
from tests.replay.test_rerank import _folder
from tests.replay.test_rerank import paired as paired_fixture
from tests.replay.test_run import _replay
from tools.replay_diagnostics import aligned_window, main

paired = paired_fixture


def _rows(  # noqa: PLR0913 - one block of equal synthetic rows
    name: str,
    count: int,
    *,
    truth: int = 0,
    reference: int = 0,
    combined: int = 0,
    score: float = 0.65,
    threshold: float | None = 0.8,
    key: str = "shop a",
    text: str = "regular a",
) -> tuple[EvaluationRow, ...]:
    filed = threshold is not None and score >= threshold
    return tuple(
        EvaluationRow(
            f"private-{name}-{i}",
            text,
            truth,
            reference,
            combined,
            True,
            score,
            score,
            key=key,
            original_filed=filed,
            reranked_filed=filed,
            reranked_threshold=threshold,
        )
        for i in range(count)
    )


def _window(*blocks: Sequence[EvaluationRow]) -> DiagnosticInputs:
    history = tuple(
        HistoryRow(f"past-{i}", "regular a", 0 if i < 12 else 1, key="shop a") for i in range(15)
    )
    return DiagnosticInputs(history, tuple(row for block in blocks for row in block))


def test_req_016_47_combined_recipe_and_alignment(
    paired: LockedProject, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    """Only the reference and combined pair, aligned and filed as saved, is analysed."""
    stand_in_backends(monkeypatch, paired.root)
    write_arms(paired.root, ("reference", "category", "combined"))
    report = _replay(paired, "--windows", "8", "--min-test", "1")
    assert report["failures"] == []
    folder = _folder(paired, report) / "replay"
    (folder / "experiment.json").write_text("not read", encoding="utf-8")

    def protected_access(*args: object) -> None:
        pytest.fail("The diagnostics accessed the protected store.")

    monkeypatch.setattr(Project, "protected", protected_access)
    monkeypatch.setattr("subledger.storage.project.ProtectedStore.open", protected_access)
    common = ["--project", str(paired.root), "--run", report["run_id"], "--seed", "1337"]
    combined = [*common, "--original", "reference", "--reranked", "combined"]
    capfd.readouterr()
    assert main(combined) == 0
    completed = capfd.readouterr()
    output = json.loads(completed.out)
    assert output["evaluation_rows"] > 0
    assert output["combined_shortlist_hit"] is None
    assert output["deferred"].keys() >= {"totals", "by_score_margin", "by_text_familiarity"}
    assert completed.err == ""
    for secret in ("row_id", "alpha", "bravo", "crimson", "regular ", str(paired.root)):
        assert secret not in completed.out

    for refused in (
        [*common, "--original", "reference", "--reranked", "category"],
        [*common, "--original", "combined", "--reranked", "reference"],
        [*common, "--original", "category", "--reranked", "combined"],
        [*combined, "--encoder", str(paired.root)],
    ):
        assert main(refused) == 2
        assert capfd.readouterr().out == ""

    # Without weights the category evidence still changes the answer, and the right one
    # is outside the head's top five.
    reference = {"a": HistoryRow("a", "private", 1)}
    base = {"a": {"label": "old", "confidence": "0.7", "filed": 1}}
    changed: dict[str, object] = {
        "original_label": "old",
        "original_confidence": "0.7",
        "label": "new",
        "confidence": "0.5",
        "threshold": "0.6",
        "filed": 0,
        "route": "model",
        "rerank_status": "one_outcome",
        "original_correct": 0,
        "reranked_correct": 1,
        "top5_correct": 0,
    }
    categories = {"old": 0, "new": 1}
    (row,) = aligned_window(reference, base, {"a": changed}, categories, combined=True)
    assert (row.original, row.reranked, row.shortlist_hit) == (0, 1, None)
    assert row.reranked_threshold == 0.6
    with pytest.raises(ReplayError):
        aligned_window(reference, base, {"a": changed}, categories)
    for wrong in (
        changed | {"filed": 1},
        {key: value for key, value in changed.items() if key != "threshold"},
        changed | {"original_confidence": "0.71"},
    ):
        with pytest.raises(ReplayError):
            aligned_window(reference, base, {"a": wrong}, categories, combined=True)


def test_req_016_48_deferred_tables() -> None:
    """Deferred rows are counted against each window's train rows, with no cutoff targets."""
    first = _window(
        _rows("a", 10),
        _rows("b", 10, truth=2, reference=1, combined=1, score=0.25, key="shop b", text="other"),
        _rows("c", 10, score=0.9),
    )
    second = _window(
        _rows("d", 10, truth=2, reference=2, combined=2, threshold=None, key="", text="")
    )
    result = deferred_report((first, second), min_group=5)
    deferred = result["deferred"]

    def cell(correct: int, wrong: int) -> dict[str, int]:
        return {"rows": correct + wrong, "correct": correct, "wrong": wrong}

    assert deferred["totals"] == cell(20, 10)
    margin = deferred["by_score_margin"]
    assert margin["-0.20_to_-0.10"] == cell(10, 0)
    assert margin["below_-0.50"] == cell(0, 10)
    assert margin["no_threshold"] == cell(10, 0)
    assert deferred["by_label_agreement"] == {"agree": cell(20, 10), "disagree": cell(0, 0)}
    volume = deferred["by_predicted_category_train_rows"]
    assert (volume["10+"], volume["2-4"], volume["0"]) == (cell(10, 0), cell(0, 10), cell(10, 0))
    assert deferred["by_merchant_familiarity"] == {
        "seen": cell(10, 0),
        "unseen": cell(0, 10),
        "no_key": cell(10, 0),
    }
    assert deferred["by_text_familiarity"] == {
        "seen": cell(10, 0),
        "unseen": cell(0, 10),
        "empty": cell(10, 0),
    }
    assert result["combined_shortlist_hit"] is None
    curves = result["coverage"]
    assert curves["combined"]["recorded"]["n_filed"] == 10
    assert curves["combined"]["curve"]
    assert "targets" not in curves["reference"] | curves["combined"]
    assert "private-" not in json.dumps(result)


def test_req_016_49_small_cells_across_releases() -> None:
    """Small cells, their complements and differences with earlier releases are withheld."""
    # Two rows in one margin bin withhold a second value with them.
    small = _window(
        _rows("a", 2, score=0.79),
        _rows("b", 6),
        _rows("c", 8, score=0.55),
        _rows("d", 10, score=0.9),
    )
    result = deferred_report((small,), min_group=5)["deferred"]
    assert result["totals"]["correct"] == 16
    margin = result["by_score_margin"]
    assert margin["-0.05_to_-0.01"] is None
    assert margin["-0.20_to_-0.10"] is None
    assert margin["-0.50_to_-0.20"] == {"rows": 8, "correct": 8, "wrong": 0}

    # One regression in one month: the agreement table loses its right and wrong counts.
    months = tuple(
        _window(
            _rows(f"a{month}", 6, truth=1, combined=1),
            _rows(f"b{month}", regressed, combined=1),
            _rows(f"c{month}", 10),
            _rows(f"d{month}", 10, truth=1),
        )
        for month, regressed in enumerate((1, 6))
    )
    result = deferred_report(months, min_group=5)["deferred"]
    assert result["by_label_agreement"] == {
        "agree": {"rows": 40, "correct": None, "wrong": None},
        "disagree": {"rows": 19, "correct": None, "wrong": None},
    }

    # Twelve corrections were released, ten of them deferred: the table would give the two back.
    transitions = _window(
        _rows("a", 10, truth=1, combined=1),
        _rows("b", 2, truth=1, combined=1, score=0.9),
        _rows("c", 10),
        _rows("d", 10, score=0.9),
    )
    result = deferred_report((transitions,), min_group=5)["deferred"]
    assert result["totals"]["rows"] == 20
    assert result["by_label_agreement"] is None

    # Ten seen texts among twelve repeat payees would give two rows back.
    nested = _window(
        _rows("a", 10),
        _rows("b", 2, text="new words"),
        _rows("c", 8, text="new words", key="shop b"),
        _rows("d", 10, score=0.9),
    )
    result = deferred_report((nested,), min_group=5)["deferred"]
    assert result["by_merchant_familiarity"]["seen"]["rows"] == 12
    assert result["by_text_familiarity"] is None

    # A lone wrong deferred row leaves no right and wrong split anywhere.
    lone = _window(_rows("a", 12), _rows("b", 1, truth=1), _rows("c", 10, truth=1, score=0.9))
    result = deferred_report((lone,), min_group=5)["deferred"]
    assert result["totals"] == {"rows": 13, "correct": None, "wrong": None}
    assert result["by_score_margin"]["-0.20_to_-0.10"] == {
        "rows": 13,
        "correct": None,
        "wrong": None,
    }
