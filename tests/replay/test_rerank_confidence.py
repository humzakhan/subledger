"""Synthetic acceptance for the evidence confidence. No GPU or model weights."""

import json
import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from subledger.api import replay, replay_dedicated_rerank, run
from subledger.api.replay_prediction_evidence import (
    ReplayEvidenceCapture,
    WindowPredictionEvidence,
)
from subledger.api.replay_rerank_confidence import (
    Calibrate,
    EvidenceConfidence,
    evidence_examples,
)
from subledger.backends import dedicated_rerank
from subledger.backends.confidence import RankedPrediction
from subledger.backends.local_cuda import LocalCudaBackend
from subledger.backends.prediction_evidence import PredictionEvidence
from subledger.backends.predictions import DevPrediction
from subledger.backends.rerank_confidence import EvidenceFit, fit_evidence
from subledger.backends.rows import LabelledRow, read_rows
from subledger.core import ErrorCode, JsonValue, SubledgerError
from subledger.registry.loader import load_registry
from subledger.replay import WindowSettings
from subledger.replay.confidence import history_months, history_windows
from subledger.storage.parquet import read_parquet
from subledger.storage.project import Project
from subledger.storage.runs import RunStore
from tests.cli.conftest import TASK, LockedProject
from tests.replay.test_embedding_benchmark import (
    _CHALLENGER,  # pyright: ignore[reportPrivateUsage]
    _REFERENCE,  # pyright: ignore[reportPrivateUsage]
    _hardware,  # pyright: ignore[reportPrivateUsage]
    _write,  # pyright: ignore[reportPrivateUsage]
)

_RERANK = "  category_rerank: qwen3_4b_fp16_v1\n"
_BASELINE = _CHALLENGER.replace("challenger", "baseline") + _RERANK
_FITTED = _CHALLENGER.replace("challenger", "fitted") + _RERANK
_OPTION = "  rerank_confidence: evidence_logistic_v1\n"


def _gpu_free(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SUBLEDGER_AGENT", raising=False)
    monkeypatch.setattr(LocalCudaBackend, "not_ready_reason", lambda _: None)
    monkeypatch.setattr(LocalCudaBackend, "unavailable_methods", lambda _: {})
    monkeypatch.setattr(run, "require_weights", lambda *_: None)
    monkeypatch.setattr(run, "detect_hardware", lambda: _hardware(12_288))
    monkeypatch.setattr(replay_dedicated_rerank, "detect_hardware", lambda: _hardware(12_288))
    monkeypatch.setattr(replay_dedicated_rerank.ModelSource, "present", lambda *_: None)


def _request(project: LockedProject) -> replay.ReplayRunRequest:
    return replay.ReplayRunRequest(
        project=project.root,
        task=TASK,
        dataset=[project.dataset_id],
        file=project.root / "candidates.yaml",
    )


def test_req_016_73_option_identity_and_refusals(
    months_project: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The option must be a dedicated replay-only setting that leaves other entries as they were."""
    project = months_project
    _gpu_free(monkeypatch)
    request = _request(project)
    opened = Project.open(project.root)
    _write(project, _REFERENCE, _BASELINE)
    before = replay._candidates(request, opened)  # pyright: ignore[reportPrivateUsage]
    _write(project, _REFERENCE, _BASELINE, _FITTED + _OPTION)
    found = replay._candidates(request, opened)  # pyright: ignore[reportPrivateUsage]
    assert [item.settings for item in found[:2]] == [item.settings for item in before]
    assert found[2].settings != found[1].settings
    config = replay._entry_config(found[1].entry)  # pyright: ignore[reportPrivateUsage]
    assert "rerank_confidence" not in config

    args = ("--task", TASK, "--dataset", project.dataset_id, "--file", str(request.file))
    assert project.run("run", "batch", *args).error_code == "E_VALIDATION"
    with pytest.raises(SubledgerError, match="sidecars"):
        replay.run_replay(request, evidence=ReplayEvidenceCapture(2))
    top_five = _OPTION + "  category_rerank: top5_neighbour_logit_v1\n"
    for wrong in (
        _REFERENCE + _OPTION,
        _CHALLENGER + _OPTION,
        _CHALLENGER + top_five,
        _FITTED + _OPTION.replace("evidence_logistic_v1", "other"),
    ):
        _write(project, _REFERENCE.replace("reference", "first"), wrong)
        with pytest.raises(SubledgerError) as err:
            replay._candidates(request, opened)  # pyright: ignore[reportPrivateUsage]
        assert err.value.code == ErrorCode.E_VALIDATION


def _signal(level: float) -> PredictionEvidence:
    return PredictionEvidence(
        chosen_head_probability=level,
        chosen_log_yes=math.log(level),
        head_top_gap=level / 2,
        final_margin=level / 2,
        head_agrees=True,
        nearest_train_similarity=level,
        neighbour_agreement=level,
    )


def _assert_history_plan() -> None:
    # Two rows a month. March has none, so the history of September loses it and takes no other.
    rows = [
        (f"{month:02d}-{i}", f"2026-{month:02d}-0{i + 1}", "ab"[i])
        for month in (1, 2, 4, 5, 6, 7, 8, 9)
        for i in range(2)
    ]
    settings = WindowSettings(min_train=2, min_tune=2, min_test=50)
    past = history_windows(rows, settings)
    assert history_months("2026-09", 2) == ("2026-03", "2026-04", "2026-05", "2026-06")
    assert [name for name in history_months("2026-09", 2) if name in past] == [
        "2026-04",
        "2026-05",
        "2026-06",
    ]
    assert past["2026-06"].tune_ids == ("04-0", "04-1", "05-0", "05-1")
    assert max(past["2026-06"].train_ids) < min(past["2026-06"].tune_ids)


def _assert_fit_support() -> None:
    good, bad = (_signal(0.9), True), (_signal(0.2), False)
    month = [good, bad] * 13
    assert fit_evidence([month, month]) is not None
    assert fit_evidence([month + month, []]) is None  # one usable month
    assert fit_evidence([month[:24], month]) is not None
    assert fit_evidence([month[:23], month]) is None  # 49 rows
    assert fit_evidence([[good] * 30, [good] * 30]) is None  # one outcome
    for missing in (
        replace(good[0], final_margin=None),
        replace(good[0], chosen_head_probability=0.0),
        replace(good[0], chosen_log_yes=math.nan),
    ):
        assert fit_evidence([month, [*month, (missing, True)]]) is None
    fit = fit_evidence([month, month])
    assert isinstance(fit, EvidenceFit)
    scores = fit.scores([good[0], bad[0]])
    assert scores is not None
    assert scores[0] > scores[1]
    assert fit.scores([good[0], replace(good[0], neighbour_agreement=None)]) is None


def test_req_016_74_earlier_fit_and_exact_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The fit must use earlier model rows only and must fall back to section 1.15 exactly."""
    _assert_history_plan()
    _assert_fit_support()
    tune = [LabelledRow(f"t{i}", {"description": f"t{i}"}, "a") for i in range(2)]
    test = [{"description": "lookup"}, {"description": "query"}]
    ranked = RankedPrediction(("a", "b"), 0.6, 0.3, (0.6, 0.3))
    monkeypatch.setattr(
        dedicated_rerank, "_encode_window",
        lambda *a: dedicated_rerank.EncodedWindow(
            ("a1",), np.array([[0.0, 1.0]]), [ranked] * (len(a[2]) + len(a[3])),
            np.array([[0.0, 1.0]] * (len(a[2]) + len(a[3]))),
        ),
    )  # fmt: skip
    monkeypatch.setattr(
        replay_dedicated_rerank, "lookup_first_dev",
        lambda *_: [(row, DevPrediction(row.row_id, "a", 0.6), False) for row in tune],
    )  # fmt: skip
    monkeypatch.setattr(
        replay_dedicated_rerank, "load_decision", lambda *_: SimpleNamespace(threshold=0.9)
    )
    monkeypatch.setattr(
        replay_dedicated_rerank, "load_predictor",
        lambda *_: SimpleNamespace(predict=lambda _: [
            {"label": "b", "confidence": 1.0}, {"label": "a", "confidence": 0.0},
        ]),
    )  # fmt: skip
    monkeypatch.setattr(
        replay_dedicated_rerank, "score_window",
        lambda prepare, _: prepare()(lambda pairs: [-0.1, -3.0][: len(pairs)]),
    )  # fmt: skip
    entry = load_registry().get("qwen3-reranker-4b")
    train = [LabelledRow("a1", {"description": "a1"}, "a")]
    args = (tmp_path, tmp_path / "dev", "0.01", entry, train, test, ("description",))
    predict = replay_dedicated_rerank.predict_dedicated_window
    baseline = predict(*args)
    seen: list[int] = []

    def replaced(signals: Sequence[PredictionEvidence]) -> list[float]:
        seen.append(len(signals))
        return [0.7, 0.8] if len(signals) == 2 else [0.75]  # the tune rows, the model test row

    results, threshold, extras = predict(*args, calibrate=lambda _: replaced)
    assert seen == [2, 1]  # the tune rows are scored first
    assert [r.label for r in results] == [r.label for r in baseline[0]]
    assert [r.confidence for r in results] == [1.0, 0.75]
    assert threshold == 0.7  # from the fitted values of the tune rows, not of the test row
    assert extras[0] == baseline[2][0]
    assert extras[1] == {"route": "model", "threshold": "0.7", "filed": 1}
    assert predict(*args, calibrate=lambda _: None) == baseline

    only_test: list[WindowPredictionEvidence] = []
    history = predict(tmp_path, None, *args[2:], capture=only_test.append)
    assert history[1] is None
    assert only_test[0].tune == ()
    assert [item is None for item in only_test[0].test] == [True, False]


def _direct(  # noqa: PLR0913, PLR0917 - one synthetic window
    folder: Path,
    monkeypatch: pytest.MonkeyPatch,
    tune: Sequence[str],
    test: Sequence[str],
    calibrate: Calibrate | None = None,
    capture: Callable[[WindowPredictionEvidence], None] | None = None,
) -> tuple[object, float | None, object]:
    """One model-routed window by row name. A `gap` row has no finite query vector."""

    def encode(
        _path: Path,
        texts: Sequence[str],
        tune_rows: Sequence[Mapping[str, JsonValue]],
        test_rows: Sequence[Mapping[str, JsonValue]],
    ) -> dedicated_rerank.EncodedWindow:
        names = [str(row["description"]) for row in (*tune_rows, *test_rows)]
        answers = [
            RankedPrediction(("a", "b"), p, 2 * p - 1, (p, 1 - p))
            for p in (0.55 + 0.05 * int(name[-1]) for name in names)
        ]
        # Rows that end in one digit have equal confidences. A `u` row has other signals.
        shapes = {"g": [math.nan] * 2, "u": [0.6, 0.8]}
        vectors = [shapes.get(name[0], [0.0, 1.0]) for name in names]
        return dedicated_rerank.EncodedWindow(
            tuple(texts), np.array([[0.0, 1.0]] * len(texts)), answers, np.array(vectors)
        )

    rows = [LabelledRow(n, {"description": n}, "ab"[int(n[-1]) % 2]) for n in tune]
    monkeypatch.setattr(dedicated_rerank, "_encode_window", encode)
    monkeypatch.setattr(
        replay_dedicated_rerank, "lookup_first_dev",
        lambda *_: [(row, DevPrediction(row.row_id, "a", 0.0), False) for row in rows],
    )  # fmt: skip
    monkeypatch.setattr(
        replay_dedicated_rerank, "load_decision", lambda *_: SimpleNamespace(threshold=0.9)
    )
    monkeypatch.setattr(
        replay_dedicated_rerank, "load_predictor",
        lambda *_: SimpleNamespace(
            predict=lambda found: [{"label": "a", "confidence": 0.0} for _ in found]
        ),
    )  # fmt: skip
    return replay_dedicated_rerank.predict_dedicated_window(
        folder,
        folder / "dev",
        "0.5",
        load_registry().get("qwen3-reranker-4b"),
        [LabelledRow("a1", {"description": "a1"}, "a")],
        [{"description": name} for name in test],
        ("description",),
        calibrate=calibrate,
        capture=capture,
    )


def _scoring(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        replay_dedicated_rerank, "score_window",
        lambda prepare, _: prepare()(lambda pairs: [-0.1, -3.0][: len(pairs)]),
    )  # fmt: skip


def _no_history(_: object) -> list[tuple[PredictionEvidence, bool]]:
    raise AssertionError("every history month is answered already")


def _supported_history() -> EvidenceConfidence:
    rows = [
        (f"{month:02d}-{i}", f"2026-{month:02d}-0{i + 1}", "ab"[i])
        for month in (1, 2, 4, 5, 6, 7, 8, 9)
        for i in range(2)
    ]
    past = history_windows(rows, WindowSettings(min_train=2, min_tune=2, min_test=50))
    month = [(_signal(0.9), True), (_signal(0.2), False)] * 13
    return EvidenceConfidence(past, 2, answered=dict.fromkeys(past, month))


def test_req_016_74_test_rows_never_change_the_decision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Only history and tune rows may choose fit, fallback and threshold."""
    _scoring(monkeypatch)
    tune = ["t0", "t1", "t2", "t3"]
    status = tmp_path / "status"

    def run_window(
        state: EvidenceConfidence, tune_rows: Sequence[str], test_rows: Sequence[str]
    ) -> tuple[object, float | None, object]:
        calibrate = state.calibrator("2026-09", _no_history)
        found = _direct(tmp_path, monkeypatch, tune_rows, test_rows, calibrate)
        state.save(status, "2026-09")
        return found

    fitted = run_window(_supported_history(), tune, ["q1", "q2"])
    assert status.read_text(encoding="utf-8") == "fitted"
    assert run_window(_supported_history(), tune, ["q8", "q9"])[1] == fitted[1]

    # A fitted window with an incomplete test row is refused. It does not become a fallback.
    with pytest.raises(SubledgerError) as refused:
        run_window(_supported_history(), tune, ["q1", "gap2"])
    assert refused.value.code is ErrorCode.E_CHECK_FAILED

    # An incomplete tune row, or no history, is a fallback that asks nothing of the test rows.
    incomplete = ["t0", "gap1", "t2", "t3"]
    baseline = _direct(tmp_path, monkeypatch, incomplete, ["q1", "gap2"])
    assert run_window(_supported_history(), incomplete, ["q1", "gap2"]) == baseline
    assert status.read_text(encoding="utf-8") == "fallback"
    baseline = _direct(tmp_path, monkeypatch, tune, ["gap2"])
    assert run_window(EvidenceConfidence({}, 2), tune, ["gap2"]) == baseline
    assert status.read_text(encoding="utf-8") == "fallback"


type _Found = list[tuple[int, RankedPrediction, str, float]]
type _Signals = list[tuple[int, PredictionEvidence]]
type _Damage = Callable[[_Found, _Signals], object]


def _damaged(
    folder: Path,
    monkeypatch: pytest.MonkeyPatch,
    damage: _Damage,
    names: tuple[Sequence[str], Sequence[str]],
    *,
    wanted: bool,
) -> None:
    """Score a window and let `damage` change its predictions and signals before use."""
    made: list[dedicated_rerank.WindowEvidence] = []
    build = dedicated_rerank.WindowEvidence

    def recorded(*args: object) -> dedicated_rerank.WindowEvidence:
        made.append(build(*args))  # pyright: ignore[reportArgumentType]
        return made[-1]

    def score(
        prepare: Callable[[], Callable[[dedicated_rerank.PairScorer], _Found]], _: object
    ) -> _Found:
        found = prepare()(lambda pairs: [-0.1, -3.0][: len(pairs)])
        signals = made[-1].capture
        damage(found, [] if signals is None else signals)
        return found

    with monkeypatch.context() as patched:
        patched.setattr(replay_dedicated_rerank, "WindowEvidence", recorded)
        patched.setattr(replay_dedicated_rerank, "score_window", score)
        capture: Callable[[WindowPredictionEvidence], None] | None = (
            (lambda _: None) if wanted else None
        )
        _direct(folder, patched, *names, capture=capture)


def _refused(
    folder: Path,
    monkeypatch: pytest.MonkeyPatch,
    damage: _Damage,
    names: tuple[Sequence[str], Sequence[str]],
    *,
    wanted: bool,
) -> None:
    with pytest.raises(SubledgerError) as error:
        _damaged(folder, monkeypatch, damage, names, wanted=wanted)
    assert error.value.code is ErrorCode.E_CHECK_FAILED


def _swap[T](items: list[T], first: int) -> None:
    items[first], items[first + 1] = items[first + 1], items[first]


def test_req_016_74_tied_rows_cannot_change_places(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Equal confidences must not let a prediction or its signals take another row's place."""
    names = (["t0", "u0"], ["q0", "u10"])
    seen: list[object] = []
    _damaged(
        tmp_path, monkeypatch,
        lambda found, signals: seen.extend([{row[-1] for row in found}, [*signals]]),
        names, wanted=True,
    )  # fmt: skip
    confidences, signals = seen
    assert isinstance(confidences, set)
    assert len(confidences) == 1  # all four rows tie
    assert isinstance(signals, list)
    assert signals[0] != signals[1]
    # Within tune, across the tune and test boundary, and within test.
    for first in range(3):
        _refused(tmp_path, monkeypatch, lambda _, s, i=first: _swap(s, i), names, wanted=True)
        for wanted in (False, True):
            _refused(tmp_path, monkeypatch, lambda f, _, i=first: _swap(f, i), names, wanted=wanted)


def test_req_016_74_miscounted_predictions_are_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Short, long or misaligned predictions and signals must fail with a check error."""

    def refused(damage: _Damage, *, wanted: bool) -> None:
        _refused(tmp_path, monkeypatch, damage, (["t0", "t1"], ["q2", "q3"]), wanted=wanted)

    for wanted in (False, True):
        refused(lambda found, _: found.pop(), wanted=wanted)
        refused(lambda found, _: found.append(found[-1]), wanted=wanted)
    refused(lambda _, signals: signals.pop(), wanted=True)
    refused(lambda _, signals: signals.append(signals[-1]), wanted=True)
    refused(lambda _, signals: signals.reverse(), wanted=True)

    # A short answer inside the reranker stage is the same refusal.
    monkeypatch.setattr(
        replay_dedicated_rerank, "score_window",
        lambda prepare, _: prepare()(lambda pairs: [-0.1]),
    )  # fmt: skip
    with pytest.raises(SubledgerError) as error:
        _direct(tmp_path, monkeypatch, ["t0"], ["q1"])
    assert error.value.code is ErrorCode.E_CHECK_FAILED

    with pytest.raises(SubledgerError) as error:
        evidence_examples([replay.RerankPrediction("a", 0.5, None)], [_signal(0.5)], ["a"])
    assert error.value.code is ErrorCode.E_CHECK_FAILED


def _month(description: str) -> int:
    return int(description.split()[3]) // 60  # the fixture writes 60 rows a month


def _replay_doubles(
    monkeypatch: pytest.MonkeyPatch, scored: list[tuple[int, int, int]]
) -> Callable[[], None]:
    """Fake models and devices under the real window, evidence, fit and threshold code."""
    _gpu_free(monkeypatch)
    monkeypatch.setattr(replay, "train_steps", lambda *_: None)
    monkeypatch.setattr(
        replay, "_ordinary_predictions",
        lambda _, rows: ([replay.ConfidencePrediction("alpha", 0.5, None) for _ in rows], None),
    )  # fmt: skip
    monkeypatch.setattr(
        replay_dedicated_rerank, "lookup_first_dev",
        lambda _lookup, _model, dev: [
            (row, DevPrediction(row.row_id, "alpha", 0.5), False)
            for row in read_rows(dev, "category", ["alpha", "bravo"])
        ],
    )  # fmt: skip
    monkeypatch.setattr(
        replay_dedicated_rerank, "load_decision", lambda *_: SimpleNamespace(threshold=None)
    )
    monkeypatch.setattr(
        replay_dedicated_rerank, "load_predictor",
        lambda *_: SimpleNamespace(
            predict=lambda rows: [{"label": "alpha", "confidence": 0.0} for _ in rows]
        ),
    )  # fmt: skip

    def encode(
        _path: Path,
        texts: Sequence[str],
        tune: Sequence[Mapping[str, JsonValue]],
        test: Sequence[Mapping[str, JsonValue]],
    ) -> dedicated_rerank.EncodedWindow:
        queries = [str(row["description"]) for row in (*tune, *test)]
        months = [_month(str(row["description"])) for row in test]
        assert len(set(months)) == 1
        train_last = max(_month(text) for text in texts)
        assert train_last < months[0] - 2  # train ends before the two tune months
        assert all(months[0] - 2 <= _month(str(r["description"])) < months[0] for r in tune)
        scored.append((months[0], len(tune), len(test)))
        answers = []
        for text in queries:
            p = 0.5 + 0.08 * (int(text.split()[3]) % 5)
            answers.append(RankedPrediction(("alpha", "bravo"), p, 2 * p - 1, (p, 1 - p)))
        vectors = np.array([[1.0, 0.0]] * len(queries))
        return dedicated_rerank.EncodedWindow(
            tuple(texts), np.array([[1.0, 0.0]] * len(texts)), answers, vectors
        )

    def use() -> None:
        monkeypatch.setattr(dedicated_rerank, "_encode_window", encode)
        monkeypatch.setattr(
            replay_dedicated_rerank, "score_window",
            lambda prepare, _: prepare()(lambda pairs: [-0.1, -3.0]),
        )  # fmt: skip

    return use


def test_req_016_75_history_once_status_and_resume(
    months_project: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A replay must answer each history month once and keep only the status of each window."""
    project = months_project
    scored: list[tuple[int, int, int]] = []  # month index, tune rows, test rows
    _replay_doubles(monkeypatch, scored)()
    _write(project, _REFERENCE, _BASELINE, _FITTED + _OPTION)
    request = _request(project)
    first = replay.run_replay(request)
    report = first.data
    assert isinstance(report, replay.ReplayReport)
    assert not report.failures
    assert report.months == [f"2023-{m:02d}" for m in range(5, 13)]
    # The baseline entry scores the 8 windows. The opted-in entry scores the same 8. Every history
    # month of this data is also a scored window, so no month is answered a second time.
    assert [month for month, _, _ in scored] == [*range(4, 12), *range(4, 12)]

    store = RunStore(Project.open(project.root))
    assert first.run_id is not None
    folder = store.get(first.run_id).run_dir / "replay"
    status = json.loads((folder / "rerank_confidence.json").read_bytes())
    assert set(status) == {"isolation_tier", "scorer_code_hash", "windows"}
    assert status["windows"] == [
        {
            "entry": "fitted",
            "seed": 1337,
            "month": f"2023-{m:02d}",
            "status": "fallback"
            if m < 9
            else "fitted",  # under two history months before September
        }
        for m in range(5, 13)
    ]
    predictions = read_parquet(folder / "predictions.parquet")
    baseline, fitted = (
        [row for row in predictions.rows if row["entry"] == name] for name in ("baseline", "fitted")
    )
    assert set(predictions.columns) == {
        "row_id", "entry", "month", "seed", "label", "confidence", "filed", "is_repeat",
        "route", "threshold",
    }  # fmt: skip
    assert [row["label"] for row in fitted] == [row["label"] for row in baseline]
    early = [row["month"] < "2023-09" for row in fitted]
    assert [r["confidence"] for r, e in zip(fitted, early, strict=True) if e] == [
        r["confidence"] for r, e in zip(baseline, early, strict=True) if e
    ]
    assert [r["confidence"] for r, e in zip(fitted, early, strict=True) if not e] != [
        r["confidence"] for r, e in zip(baseline, early, strict=True) if not e
    ]

    # A resume recomputes the history of the one missing window, test rows only, and agrees.
    (folder / "windows" / "e3-2023-12.parquet").unlink()
    (folder / "windows" / "e3-2023-12.status").unlink()
    scored.clear()
    again = replay.run_replay(request.model_copy(update={"resume": first.run_id}))
    assert not again.data.failures  # type: ignore[union-attr]
    assert [(month, tune > 0) for month, tune, _ in scored] == [
        (5, False), (6, False), (7, False), (8, False), (11, True),
    ]  # fmt: skip
    assert read_parquet(folder / "predictions.parquet") == predictions
    assert json.loads((folder / "rerank_confidence.json").read_bytes()) == status

    (folder / "windows" / "e3-2023-11.status").unlink()
    broken = replay.run_replay(request.model_copy(update={"resume": first.run_id}))
    assert isinstance(broken.data, replay.ReplayReport)
    assert [(f.month, f.error_code) for f in broken.data.failures] == [
        ("2023-11", "E_CHECK_FAILED")
    ]


def test_req_016_75_failed_checkpoint_is_not_reported(
    months_project: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A window whose checkpoint was not saved or read back must not be listed as finished."""
    project = months_project
    _replay_doubles(monkeypatch, [])()
    _write(project, _REFERENCE, _BASELINE, _FITTED + _OPTION)
    request = _request(project)
    write = replay.atomic_write_bytes

    def full_disk(path: Path, data: bytes) -> None:
        if path.name == "e3-2023-10.parquet":
            raise OSError("no space left")
        write(path, data)

    def listed(run_id: str) -> tuple[list[tuple[str, str]], list[str], object]:
        folder = RunStore(Project.open(project.root)).get(run_id).run_dir / "replay"
        status = json.loads((folder / "rerank_confidence.json").read_bytes())
        return (
            [(w["month"], w["status"]) for w in status["windows"]],
            [w["month"] for w in status["windows"]],
            read_parquet(folder / "predictions.parquet"),
        )

    monkeypatch.setattr(replay, "atomic_write_bytes", full_disk)
    failed = replay.run_replay(request)
    assert failed.run_id is not None
    assert isinstance(failed.data, replay.ReplayReport)
    assert [(f.month, f.error_code) for f in failed.data.failures] == [("2023-10", "E_INTERNAL")]
    assert listed(failed.run_id)[1] == [f"2023-{m:02d}" for m in range(5, 10)]

    monkeypatch.setattr(replay, "atomic_write_bytes", write)
    resume = request.model_copy(update={"resume": failed.run_id})
    again = replay.run_replay(resume)
    assert not again.data.failures  # type: ignore[union-attr]
    clean = replay.run_replay(request)
    assert clean.run_id is not None
    assert listed(failed.run_id) == listed(clean.run_id)

    # A checkpoint that cannot be read back is not a finished window either.
    folder = RunStore(Project.open(project.root)).get(failed.run_id).run_dir / "replay"
    (folder / "windows" / "e3-2023-11.parquet").write_bytes(b"not parquet")
    broken = replay.run_replay(resume)
    assert isinstance(broken.data, replay.ReplayReport)
    assert [f.month for f in broken.data.failures] == ["2023-11"]
    assert listed(failed.run_id)[1] == [f"2023-{m:02d}" for m in range(5, 11)]
