"""Synthetic dedicated reranker acceptance. All predictors and devices are test doubles."""

from collections.abc import Callable, Mapping, Sequence
from contextlib import nullcontext
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from subledger.api import replay, replay_dedicated_rerank, run
from subledger.backends import dedicated_rerank
from subledger.backends.confidence import RankedPrediction
from subledger.backends.local_cuda import LocalCudaBackend
from subledger.backends.predictions import DevPrediction
from subledger.backends.rows import LabelledRow
from subledger.backends.torch_common import reranker
from subledger.backends.torch_common.ml import Dynamic
from subledger.backends.torch_common.weights import Weights
from subledger.core import ErrorCode, JsonValue, SubledgerError
from subledger.registry.loader import load_registry
from subledger.storage.project import Project
from subledger.storage.runs import RunStore
from tests.cli.conftest import TASK, LockedProject
from tests.replay.test_embedding_benchmark import (
    _CHALLENGER,
    _REFERENCE,
    _hardware,
    _write,
)
from tests.replay.test_run import _replay

_OPTION = "  category_rerank: qwen3_4b_fp16_v1\n"
_REVISION = "22e683669bc0f0bd69640a1354a6d0aebcfeede5"


def test_req_016_64_binds_opt_in_model_identity(
    months_project: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = months_project
    monkeypatch.setattr(LocalCudaBackend, "not_ready_reason", lambda self: None)
    monkeypatch.setattr(LocalCudaBackend, "unavailable_methods", lambda self: {})
    monkeypatch.setattr(run, "require_weights", lambda *args: None)
    monkeypatch.setattr(run, "detect_hardware", lambda: _hardware(12_288))
    monkeypatch.setattr(replay_dedicated_rerank, "detect_hardware", lambda: _hardware(12_288))
    monkeypatch.setattr(replay_dedicated_rerank.ModelSource, "present", lambda *_: None)
    registry = load_registry()
    entry = registry.resolve_for_job("qwen3-reranker-4b")
    assert (entry.revision, entry.licence, entry.memory_mb["fp16"]) == (
        _REVISION,
        "Apache-2.0",
        7671,
    )
    assert {shape.value for shape in entry.shapes} == {"classify", "match"}

    monkeypatch.setattr(replay, "_run_window", lambda *_: [])
    _write(project, _REFERENCE, _CHALLENGER + _OPTION)
    request = replay.ReplayRunRequest(
        project=project.root, task=TASK, dataset=[project.dataset_id],
        file=project.root / "candidates.yaml",
    )  # fmt: skip
    opened = Project.open(project.root)
    found = replay._candidates(request, opened)
    assert found[1].head_folders == ["embedding_head"]
    report = _replay(project, "--keep-heads")
    saved = RunStore(opened).get(report["run_id"]).config
    assert isinstance(saved["entries"], list)
    challenger = saved["entries"][1]
    assert isinstance(challenger, dict)
    assert challenger["reranker"] == {"id": entry.id, "revision": _REVISION, "dtype": "float16"}
    assert isinstance(challenger["encoder"], dict)
    assert challenger["encoder"]["id"] == "qwen3-embedding-4b"
    assert _replay(project, "--resume", report["run_id"]) == report

    moved = replace(
        registry,
        entries=tuple(
            item.model_copy(update={"revision": "a" * 40}) if item.id == entry.id else item
            for item in registry.entries
        ),
    )
    monkeypatch.setattr(replay_dedicated_rerank, "load_registry", lambda: moved)
    assert replay._candidates(request, opened)[1].settings != found[1].settings
    args = ("--task", TASK, "--dataset", project.dataset_id, "--file", str(request.file))
    changed = project.run(
        "replay", "run", *args, "--windows", "3", "--confirm-months", "1",
        "--resume", report["run_id"],
    )  # fmt: skip
    # The CLI fixture shares patched Python state for local calls.
    assert changed.error_code == "E_VALIDATION"
    assert project.run("run", "batch", *args).error_code == "E_VALIDATION"
    for wrong in (_REFERENCE, _CHALLENGER.replace("qwen3-embedding-4b", "embedding_head")):
        _write(project, _REFERENCE, wrong + _OPTION)
        with pytest.raises(SubledgerError) as err:
            replay._candidates(request, opened)
        assert err.value.code == ErrorCode.E_VALIDATION


def _row(text: str, label: str) -> LabelledRow:
    return LabelledRow(text, {"description": text}, label)


def test_req_016_65_preserves_lookup_and_respects_window(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    artifacts = tmp_path
    model = "embedding_head"
    tune = [_row("tune lookup", "a"), _row("tune model", "b")]
    monkeypatch.setattr(
        replay_dedicated_rerank, "lookup_first_dev",
        lambda *_: [
            (tune[0], DevPrediction("tune lookup", "a", 1.0), True),
            (tune[1], DevPrediction("tune model", "a", 0.4), False),
        ],
    )  # fmt: skip
    monkeypatch.setattr(
        replay_dedicated_rerank, "load_decision",
        lambda p: SimpleNamespace(threshold=0.99 if p.name == "lookup_first" else 0.8),
    )  # fmt: skip
    monkeypatch.setattr(replay_dedicated_rerank, "load_predictor", lambda _: None)
    monkeypatch.setattr(
        replay_dedicated_rerank, "route_lookup",
        lambda *_: ([{"label": "a", "confidence": 1.0}] * 2, [1]),
    )  # fmt: skip
    ranked = RankedPrediction(("a", "b", "c"), 0.4, 0.1, (0.4, 0.3, 0.1))

    def head(
        _path: Path,
        texts: Sequence[str],
        tune_inputs: Sequence[Mapping[str, JsonValue]],
        test_inputs: Sequence[Mapping[str, JsonValue]],
    ) -> dedicated_rerank.EncodedWindow:
        assert len(texts) == 5
        assert [row["description"] for row in tune_inputs] == ["tune model"]
        assert [row["description"] for row in test_inputs] == ["test model"]
        return dedicated_rerank.EncodedWindow(
            tuple(texts), np.array([[0., 1.], [0., 1.], [0., 1.], [1., 0.], [1., 0.]]),
            [ranked, ranked], np.array([[1., 0.], [1., 0.]]),
        )  # fmt: skip

    seen: list[Mapping[str, JsonValue]] = []

    def score(rows: Sequence[Mapping[str, JsonValue]]) -> list[float]:
        seen.extend(rows)
        return [-5.0, -0.1, -5.0]

    monkeypatch.setattr(dedicated_rerank, "_encode_window", head)
    monkeypatch.setattr(
        replay_dedicated_rerank, "score_window",
        lambda prepare, _runtime: prepare()(score),
    )  # fmt: skip
    history = ["a first", "b first", "b second", "b nearest", "b tied"]
    plan = load_registry().get("qwen3-reranker-4b")
    found, threshold, extra = replay_dedicated_rerank.predict_dedicated_window(
        artifacts / model, tmp_path / "dev.parquet", "0", plan,
        [_row(text, text[0]) for text in history],
        [{"description": "test lookup"}, {"description": "test model"}], ("description",),
    )  # fmt: skip
    confidence = 0.8 * (0.3 * np.exp(-0.1)) / (0.5 * np.exp(-5.0) + 0.3 * np.exp(-0.1))
    assert [(p.label, p.confidence) for p in found] == [
        ("a", 1.0),
        ("b", pytest.approx(confidence)),
    ]
    assert threshold == pytest.approx(confidence)
    assert [row["filed"] for row in extra] == [1, 1]
    assert len(seen) == 6
    b_doc = str(seen[1]["document"])
    assert b_doc.index("b nearest") < b_doc.index("b tied") < b_doc.index("b first")
    assert "b second" not in b_doc
    assert "tune model" not in b_doc
    assert "test model" not in b_doc
    tie = RankedPrediction(("a", "b"), 0.4, 0.0, (0.4, 0.4))
    assert dedicated_rerank.combine(tie, [0.0, 0.0])[0] == "a"


def test_req_016_66_separates_cuda_models_and_checks_answer_tokens(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    entry = load_registry().get("qwen3-reranker-4b")
    weights = Weights(entry, tmp_path)
    events: list[str] = []
    tokens = SimpleNamespace(yes_id=9693, no_id=2152, rows=lambda rows: [([1], 1)] * len(rows))
    monkeypatch.setattr(reranker, "_load_prompt", lambda *_, **_kwargs: tokens)

    def base(_path: Path, device: str, dtype: str, *, four_bit: bool) -> Dynamic:
        assert (device, dtype, four_bit) == ("cuda", "float16", False)
        events.append("reranker")
        return SimpleNamespace(eval=object)

    def logits(_base: object, _prompt: object, ids: Sequence[list[int]], _device: str) -> Dynamic:
        assert ids == [[1]]
        return SimpleNamespace(
            float=lambda: SimpleNamespace(
                log_softmax=lambda **_: {(0, 1): SimpleNamespace(item=lambda: -0.4)}
            )
        )

    monkeypatch.setattr(reranker, "load_base", base)
    monkeypatch.setattr(reranker, "_answer_logits", logits)
    monkeypatch.setattr(reranker, "load_ml", lambda _: SimpleNamespace(inference_mode=nullcontext))
    monkeypatch.setattr(dedicated_rerank, "hold_lock", lambda _: nullcontext(True))
    monkeypatch.setattr(dedicated_rerank, "device_lock_path", lambda _: tmp_path)
    monkeypatch.setattr(dedicated_rerank, "require_cuda_memory", lambda _: None)
    monkeypatch.setattr(dedicated_rerank, "release_cuda_model", lambda: events.append("release"))
    monkeypatch.setattr(dedicated_rerank.ModelSource, "entry", lambda *_: entry)
    monkeypatch.setattr(dedicated_rerank.ModelSource, "verified", lambda *_: weights)

    def work(score: dedicated_rerank.PairScorer) -> list[float]:
        return score([{"query": "synthetic", "document": "a"}] * 2)

    def encode() -> Callable[[dedicated_rerank.PairScorer], list[float]]:
        events.append("encoder")
        return work

    assert dedicated_rerank.score_window(encode, entry) == [-0.4, -0.4]
    assert events == ["encoder", "release", "reranker", "release"]
    tokens.yes_id = 1
    with pytest.raises(SubledgerError) as err:
        dedicated_rerank.score_window(encode, entry)
    assert err.value.code == ErrorCode.E_CHECK_FAILED
    assert events[-3:] == ["encoder", "release", "release"]
