"""Synthetic replay selection and resume checks, with no accelerator work."""

from dataclasses import replace

import pytest

from subledger.api import replay, run
from subledger.api.replay import _Candidate, _Row  # pyright: ignore[reportPrivateUsage] - the window test double uses the real argument types
from subledger.backends.local_cuda import LocalCudaBackend
from subledger.data.models import Selection
from subledger.hardware.profile import HardwareProfile
from subledger.replay import Window
from subledger.storage.project import Project
from subledger.storage.runs import RunRecord, RunStore
from tests.cli.conftest import TASK, LockedProject
from tests.replay.test_run import _replay  # pyright: ignore[reportPrivateUsage]

_BASE = "qwen3-embedding-0.6b"
_LARGE = "qwen3-embedding-4b"
_REFERENCE = (
    "- name: reference\n  rung: embedding_head\n  backend: local-cuda\n  lookup_first: true\n"
)
_HALF = "  params: {encoder_dtype: float16, batch_size: 2}\n"
_CONTROL = _REFERENCE.replace("reference", "control") + _HALF
_CHALLENGER = _CONTROL.replace("control", "challenger").replace("embedding_head", _LARGE)


@pytest.fixture
def benchmark_project(
    months_project: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> LockedProject:
    monkeypatch.setattr(LocalCudaBackend, "not_ready_reason", lambda self: None)
    monkeypatch.setattr(LocalCudaBackend, "unavailable_methods", lambda self: {})
    monkeypatch.setattr(run, "require_weights", lambda *args: None)
    monkeypatch.setattr(run, "detect_hardware", lambda: _hardware(12_288))
    return months_project


def _hardware(vram_mb: int) -> HardwareProfile:
    return HardwareProfile(
        os="windows", arch="x86_64", accelerator="cuda", accelerator_ready=True,
        cpu_cores=4, ram_mb=32768, ram_known=True, vram_mb=vram_mb,
        detected_at="2026-12-31T00:00:00Z",
    )  # fmt: skip


def _write(project: LockedProject, *entries: str) -> None:
    (project.root / "candidates.yaml").write_text("runs:\n" + "".join(entries), encoding="utf-8")


def test_req_016_60_selects_only_explicit_local_benchmark(
    benchmark_project: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Monthly replay selects and checks the explicit frozen encoder benchmark entries."""
    project = benchmark_project
    _write(project, _REFERENCE, _CONTROL, _CHALLENGER)
    request = replay.ReplayRunRequest(
        project=project.root, task=TASK, dataset=[project.dataset_id],
        file=project.root / "candidates.yaml",
    )  # fmt: skip
    opened = Project.open(project.root)
    found = replay._candidates(request, opened)  # pyright: ignore[reportPrivateUsage]
    steps = [candidate.ready.models[0] for candidate in found]
    assert [step.base_model for step in steps] == [_BASE, _BASE, _LARGE]
    assert [step.params.get("encoder_dtype") for step in steps] == [None, "float16", "float16"]
    assert all(step.method == "embedding_head" and step.backend == "local-cuda" for step in steps)
    assert [step.params.get("batch_size") for step in steps] == [None, 2, 2]

    args = ("--task", TASK, "--dataset", project.dataset_id, "--file", str(request.file))
    assert project.run("run", "batch", *args).error_code == "E_VALIDATION"
    for invalid in (
        _CHALLENGER.replace(_HALF, ""),
        _CHALLENGER.replace("lookup_first: true", "lookup_first: false"),
        _CHALLENGER.replace("backend: local-cuda", "backend: local-mlx"),
        _CHALLENGER.replace("encoder_dtype: float16", "encoder_dtype: bfloat16"),
        _CHALLENGER.replace("batch_size: 2", "head: neighbours"),
    ):
        _write(project, _REFERENCE, invalid)
        assert project.run("replay", "run", *args).error_code == "E_VALIDATION"
    _write(project, _REFERENCE, _CHALLENGER)
    monkeypatch.setattr(run, "detect_hardware", lambda: _hardware(9205))
    assert project.run("replay", "run", *args).error_code == "E_BACKEND_UNAVAILABLE"


def test_req_016_61_binds_encoder_identity_on_resume(
    benchmark_project: LockedProject, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Benchmark settings bind ID, revision and dtype and keep legacy identity."""
    project = benchmark_project
    computed: list[int] = []

    def window(
        _project: Project,
        _record: RunRecord,
        _selection: Selection,
        rows: dict[str, _Row],
        candidate: _Candidate,
        window: Window,
    ) -> list[dict[str, object]]:
        computed.append(candidate.index)
        return [
            {
                "row_id": row_id, "entry": candidate.name, "month": window.month,
                "seed": candidate.entry.seed, "label": rows[row_id].truth,
                "confidence": "1.0", "filed": 1, "is_repeat": 0,
            }
            for row_id in window.test_ids
        ]  # fmt: skip

    monkeypatch.setattr(replay, "_run_window", window)
    _write(project, _REFERENCE)
    plain = _replay(project)
    store = RunStore(Project.open(project.root))
    legacy = store.get(plain["run_id"]).config

    _write(project, _REFERENCE, _CONTROL, _CHALLENGER)
    benchmark = _replay(project)
    config = store.get(benchmark["run_id"]).config
    hashes = [entry["settings_hash"] for entry in benchmark["entries"]]
    assert len(set(hashes)) == 3
    assert hashes[0] == plain["entries"][0]["settings_hash"]
    entries, legacy_entries = config["entries"], legacy["entries"]
    assert isinstance(entries, list)
    assert isinstance(legacy_entries, list)
    assert entries[0] == legacy_entries[0]
    advice = project.run(
        "improve", "diagnose", "--task", TASK, "--run", benchmark["run_id"],
        "--entry", "challenger",
    )  # fmt: skip
    assert advice.code == 0, advice.stdout
    assert advice.envelope["data"]["replay"]["entry"] == "challenger"
    computed.clear()
    assert _replay(project, "--resume", benchmark["run_id"]) == benchmark
    assert not computed

    registry = run.load_registry()
    moved = replace(
        registry,
        entries=tuple(
            e.model_copy(update={"revision": "a" * 40}) if e.id == _LARGE else e
            for e in registry.entries
        ),
    )
    monkeypatch.setattr(run, "load_registry", lambda: moved)
    changed = project.run(
        "replay", "run", "--task", TASK, "--dataset", project.dataset_id, "--file",
        str(project.root / "candidates.yaml"), "--windows", "3", "--confirm-months", "1",
        "--resume", benchmark["run_id"],
    )  # fmt: skip
    assert changed.error_code == "E_VALIDATION"
    assert not computed
