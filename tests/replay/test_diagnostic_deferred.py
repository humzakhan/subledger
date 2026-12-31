"""Synthetic acceptance tests for the deferred rows of the category evidence replay."""

import json
from collections.abc import Sequence
from dataclasses import replace
from os import stat_result
from pathlib import Path

import pytest

import tools.replay_diagnostics as tool
from subledger.api.batch import RunEntry
from subledger.replay.diagnostic_deferred import deferred_report
from subledger.replay.diagnostic_sidecar import sidecar_readers
from subledger.replay.diagnostic_types import (
    Answers,
    DiagnosticInputs,
    EvaluationRow,
    HistoryRow,
)
from subledger.replay.errors import ReplayError
from subledger.replay.experiment import PredictionPair
from subledger.replay.windows import Window
from subledger.storage.project import Project
from tests.cli.conftest import LockedProject
from tests.replay.test_experiment import stand_in_backends, write_arms
from tests.replay.test_rerank import _folder
from tests.replay.test_rerank import paired as paired_fixture
from tests.replay.test_run import _replay
from tools.replay_diagnostics import aligned_window, main, require_combined_run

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


def _sidecars(windows: Sequence[DiagnosticInputs], *others: Answers) -> list[list[frozenset[str]]]:
    """What the experiment file of the combined entry and any other one can hold."""
    labels: dict[str, str] = {}
    months: list[Window] = []
    for index, window in enumerate(windows):
        history = {f"{index}-{row.row_id}": row.category for row in window.history}
        test = {row.row_id: row.reference for row in window.evaluation}
        labels |= {key: str(category) for key, category in (history | test).items()}
        months.append(
            Window(month=f"m{index}", train_ids=tuple(history), tune_ids=(), test_ids=tuple(test))
        )
    rows = [(f"m{i}", row) for i, window in enumerate(windows) for row in window.evaluation]

    def saved(categories: Sequence[int]) -> list[dict[str, object]]:
        return [
            {"month": month, "row_id": row.row_id, "label": str(category)}
            for (month, row), category in zip(rows, categories, strict=True)
        ]

    reference = saved([row.original for _, row in rows])
    arms = [saved([row.reranked for _, row in rows])]
    arms.extend(saved([other[row.row_id][0] for _, row in rows]) for other in others)
    pairs = {place: PredictionPair(reference, arm) for place, arm in enumerate(arms)}
    return sidecar_readers(months, labels, ("0", "1", "2", "3"), pairs)


def _check_sidecar_refusal(
    folder: Path,
    combined: list[str],
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    # Older code could count these entries in either sidecar, so its presence is enough.
    for name in ("rerank.json", "confidence.json"):
        (folder / name).write_text("not read", encoding="utf-8")
        assert main(combined) == 2
        refusal = capfd.readouterr()
        assert refusal.out == ""
        assert "sidecar" in refusal.err
        (folder / name).unlink()
    lstat = Path.lstat

    def denied(path: Path) -> stat_result:
        if path.name == "confidence.json":
            raise PermissionError("private detail")
        return lstat(path)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "lstat", denied)
        assert main(combined) == 2
        refusal = capfd.readouterr()
        assert refusal.out == ""
        assert "private detail" not in refusal.err


def test_req_016_47_combined_recipe_and_alignment(
    paired: LockedProject, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    """Only the reference and combined pair, aligned and filed as saved, is analysed."""
    stand_in_backends(monkeypatch, paired.root)
    write_arms(paired.root, ("reference", "category", "pooled", "combined"))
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
    published: list[int] = []
    readers: list[int] = []
    report_of = tool.deferred_report

    def spy(
        windows: Sequence[DiagnosticInputs],
        *,
        others: Sequence[Answers],
        sidecars: Sequence[Sequence[frozenset[str]]],
    ) -> dict[str, object]:
        published.extend(len(arm) for arm in others)
        readers.append(len(sidecars))
        return report_of(windows, others=others, sidecars=sidecars)

    monkeypatch.setattr(tool, "deferred_report", spy)
    capfd.readouterr()
    assert main(combined) == 0
    completed = capfd.readouterr()
    output = json.loads(completed.out)
    assert output["evaluation_rows"] > 0
    assert output["combined_shortlist_hit"] is None
    assert output["deferred"].keys() >= {"totals", "by_score_margin", "by_text_familiarity"}
    assert completed.err == ""
    # The category only and pooled only arms are public too.
    assert published == [output["evaluation_rows"]] * 2
    assert readers[0] >= 1
    for secret in ("row_id", "alpha", "bravo", "crimson", "regular ", str(paired.root)):
        assert secret not in completed.out

    for refused in (
        [*common, "--original", "reference", "--reranked", "category"],
        [*common, "--original", "combined", "--reranked", "reference"],
        [*common, "--original", "category", "--reranked", "combined"],
        [*combined, "--encoder", str(paired.root)],
        [*combined, "--min-group", "6"],
    ):
        assert main(refused) == 2
        assert capfd.readouterr().out == ""

    _check_sidecar_refusal(folder, combined, monkeypatch, capfd)

    both = {
        "category_intelligence": "frozen_cosine_v1",
        "rerank_history": "rolling_logit_v1",
        "rung": "embedding_head",
        "lookup_first": True,
    }
    entry = RunEntry.model_validate(both)
    require_combined_run([entry])
    for other in (
        entry,
        entry.model_copy(update={"seed": entry.seed + 1}),
        entry.model_copy(
            update={
                "category_intelligence": None,
                "rerank_history": None,
                "category_rerank": "top5_neighbour_logit_v1",
            }
        ),
    ):
        with pytest.raises(ReplayError):
            require_combined_run([entry, other])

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
    result = deferred_report((first, second))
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
    assert result["disclosure_check_too_large"] is False
    curves = result["coverage"]
    assert curves["combined"]["recorded"]["n_filed"] == 10
    assert curves["combined"]["curve"]
    assert "targets" not in curves["reference"] | curves["combined"]
    assert "private-" not in json.dumps(result)


def _check_written_counts(months: Sequence[DiagnosticInputs]) -> None:
    """Only the counts that experiment.json can hold are public, and no small one is printed."""
    # The regressions among unseen categories are too few to be written, so they stay
    # protected: the regressed count of 10 less 8 seen wrong rows would give those 2.
    # One history category for every answer, so that no other table holds the sum back.
    history = tuple(
        HistoryRow(f"past-{i}", "regular a", (0, 1, 3)[i % 3], key="shop a") for i in range(36)
    )
    hidden = _window(
        _rows("a", 8, combined=1),
        _rows("b", 2, truth=2, reference=2, text="new words"),
        _rows("c", 5, reference=1),
        _rows("d", 8, reference=1, combined=3, text="new words"),
        _rows("e", 2, reference=1, combined=1, text="new words"),
        _rows("f", 10),
    )
    hidden = replace(hidden, history=history)
    assert deferred_report((hidden,))["deferred"]["by_text_familiarity"] is not None
    result = deferred_report((hidden,), sidecars=_sidecars((hidden,)))["deferred"]
    assert result["by_text_familiarity"] is None

    # A version before the monthly fix wrote the 7 regressions that the current one hides.
    assert any(7 in map(len, reader) for reader in _sidecars(months))

    # The monthly counts state the 2 filed rows, but no coverage point repeats them.
    filed = _window(_rows("a", 20), _rows("b", 2, score=0.9))
    curves = deferred_report((filed,))["coverage"]
    for arm_name in ("reference", "combined"):
        assert curves[arm_name]["recorded"] is None
        assert all(point["n_filed"] in {0, 22} for point in curves[arm_name]["curve"])


def test_req_016_49_small_cells_across_releases() -> None:
    """Small cells, their complements and differences with earlier releases are withheld."""
    # Two rows in one margin bin withhold a second value with them.
    small = _window(
        _rows("a", 2, score=0.79),
        _rows("b", 6),
        _rows("c", 8, score=0.55),
        _rows("d", 10, score=0.9),
    )
    result = deferred_report((small,))["deferred"]
    assert result["totals"]["correct"] == 16
    margin = result["by_score_margin"]
    # Confidence 0.79 against 0.8 is on the bound, which belongs to the first bin.
    assert margin["-0.01_to_0"] is None
    assert margin["-0.05_to_-0.01"] == {"rows": 0, "correct": 0, "wrong": 0}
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
    result = deferred_report(months)["deferred"]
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
        _rows("e", 8, truth=1, score=0.9),
        _rows("f", 8, combined=1, score=0.9),
    )
    # A reference that filed nothing keeps the monthly counts from stating the two filed rows.
    unfiled = tuple(replace(row, original_filed=False) for row in transitions.evaluation)
    window = replace(transitions, evaluation=unfiled)
    result = deferred_report((window,), sidecars=_sidecars((window,)))["deferred"]
    assert result["totals"]["rows"] == 20
    assert result["by_label_agreement"] is None

    # Ten seen texts among twelve repeat payees would give two rows back.
    nested = _window(
        _rows("a", 10),
        _rows("b", 2, text="new words"),
        _rows("c", 8, text="new words", key="shop b"),
        _rows("d", 10, score=0.9),
    )
    result = deferred_report((nested,))["deferred"]
    assert result["by_merchant_familiarity"]["seen"]["rows"] == 12
    assert result["by_text_familiarity"] is None

    # A lone wrong deferred row leaves no right and wrong split anywhere.
    lone = _window(_rows("a", 12), _rows("b", 1, truth=1), _rows("c", 10, truth=1, score=0.9))
    result = deferred_report((lone,))["deferred"]
    assert result["totals"] == {"rows": 13, "correct": None, "wrong": None}
    assert result["by_score_margin"]["-0.20_to_-0.10"] == {
        "rows": 13,
        "correct": None,
        "wrong": None,
    }

    # Three tables of 12 among 32 rows would give the 2 rows that share all three values.
    second = {"truth": 1, "reference": 1, "combined": 1}
    three = _window(
        _rows("a", 2, score=0.76),
        _rows("b", 10, score=0.76, text="new words", **second),
        _rows("c", 10, text="new words"),
        _rows("d", 10, **second),
        _rows("e", 10, score=0.9),
    )
    result = deferred_report((three,))["deferred"]
    assert result["by_score_margin"]["-0.05_to_-0.01"]["rows"] == 12
    assert result["by_predicted_category_train_rows"]["10+"]["rows"] == 12
    assert result["by_text_familiarity"] is None

    # Another arm's published counts hold the 12 seen rows and 2 more.
    blocks = (
        _rows("a", 12),
        _rows("b", 8, text="new words"),
        _rows("c", 10, score=0.9),
        _rows("e", 2, score=0.9),
        _rows("f", 8, score=0.9),
    )

    def arm(*answers: tuple[int, bool]) -> Answers:
        return {
            row.row_id: answer
            for block, answer in zip(blocks, answers, strict=True)
            for row in block
        }

    monthly = arm((0, False), (0, True), (0, True), (0, False), (1, True))
    confusions = arm((2, False), (1, False), (0, True), (2, False), (1, False))
    window = _window(*blocks)
    alone = deferred_report((window,))["deferred"]
    assert alone["by_text_familiarity"]["seen"]["rows"] == 12
    result = deferred_report((window,), others=(monthly,))["deferred"]
    assert result["by_text_familiarity"] is None
    result = deferred_report(
        (window,), others=(confusions,), sidecars=_sidecars((window,), confusions)
    )["deferred"]
    assert result["by_text_familiarity"] is None
    _check_written_counts(months)
