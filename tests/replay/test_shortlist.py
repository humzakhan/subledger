"""Synthetic retained heads and monthly predictions. The predictor is a test double."""

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from weakref import ReferenceType, ref

import pytest

from subledger.api.batch import RunEntry
from subledger.api.replay import ReplayEntry, ReplayReport
from subledger.backends.base import MANIFEST_FILE, ArtifactFile, ArtifactManifest
from subledger.backends.confidence import RankedPrediction
from subledger.backends.torch_common.embedding import HEAD_WEIGHTS_FILE
from subledger.backends.torch_common.method import CONFIG_FILE, ModelConfig
from subledger.core import JsonValue, content_id, sha256_file
from subledger.data.materialize import select_rows, selected_rows
from subledger.registry.loader import load_registry
from subledger.replay import (
    RowRecord,
    Window,
    WindowSettings,
    build_windows,
    count_rows,
    settings_hash,
)
from subledger.replay.choose import Choice
from subledger.storage.parquet import ColumnKind, parquet_bytes, read_parquet
from subledger.storage.project import Project, ProjectConfig
from subledger.storage.runs import RunStore
from subledger.taskspec.loader import load_task_bytes, spec_hash
from subledger.testing.project import DatasetRow, write_dataset, write_task
from tools import replay_shortlist

_TASK = "classify-expense"
_MODEL = "qwen3-embedding-4b"
_LABELS = ["synthetic-a", "synthetic-b", "synthetic-c", "synthetic-d", "synthetic-e", "synthetic-f"]
_COLUMNS: dict[str, ColumnKind] = {
    "row_id": "string",
    "entry": "string",
    "month": "string",
    "seed": "int64",
    "label": "string",
    "confidence": "string",
    "filed": "int64",
    "is_repeat": "int64",
}


class _Predictor:
    def predict_ranked(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[RankedPrediction]:
        answers: list[RankedPrediction] = []
        for row in inputs:
            day = row["date"]
            assert isinstance(day, str)
            assert day < "2026-08"
            assert row["description"] != "Repeat payee"
            answers.append(RankedPrediction(tuple(_LABELS[:5]), 1.0, 1.0))
        return answers


def _head(path: Path, window: Window, revision: str, *, dtype: str = "float16") -> None:
    path.mkdir(parents=True, exist_ok=True)
    config = ModelConfig.model_validate(
        {
            "base_model": _MODEL,
            "revision": revision,
            "dtype": dtype,
            "classes": _LABELS,
            "text_fields": ["description"],
            "max_length": 256,
            "batch_size": 8,
        }
    )
    (path / CONFIG_FILE).write_text(config.model_dump_json(), encoding="utf-8")
    (path / HEAD_WEIGHTS_FILE).write_bytes(b"synthetic; never loaded")
    manifest = ArtifactManifest(
        format_version=1,
        files=[
            ArtifactFile(
                path=name, sha256=sha256_file(path / name), bytes=(path / name).stat().st_size
            )
            for name in (CONFIG_FILE, HEAD_WEIGHTS_FILE)
        ],
        base_model=_MODEL,
        method="embedding_head",
        adapter_format="safetensors",
        predictor="local-cuda",
        label_field="category",
        labels=_LABELS,
        seeds={"seed": 1337},
        trained_on={
            "dataset_hash": content_id(
                "dh", {"train": list(window.train_ids), "dev": list(window.tune_ids)}
            ),
            "n_train": len(window.train_ids),
            "n_dev": len(window.tune_ids),
        },
    )
    (path / MANIFEST_FILE).write_text(manifest.model_dump_json(), encoding="utf-8")


@pytest.fixture
def saved(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[list[str], Path, tuple[Window, ...], str]:
    project = Project(
        tmp_path.resolve(),
        ProjectConfig(
            schema_version=1,
            project_id="prj_0000000000000001",
            name="synthetic",
            created_at="2026-01-01T00:00:00Z",
            default_privacy_class="local_only",
        ),
        None,
    )

    def open_visible(_path: Path) -> Project:
        return project

    monkeypatch.setattr(Project, "open_visible", open_visible)
    task = write_task(project, _TASK, labels=_LABELS)
    rows = [
        DatasetRow(
            "train" if month < 7 else "dev",
            {
                "date": f"2026-{month:02d}-{i + 1:02d}",
                "description": "Repeat payee"
                if i == 0
                else f"New vendor {chr(96 + month)}{chr(96 + i)}",
            },
            {"category": _LABELS[i % len(_LABELS)]},
        )
        for month in range(1, 11)
        for i in range(7)
    ]
    dataset = write_dataset(project, _TASK, rows)
    selection = select_rows(project, _TASK, [dataset])
    visible = selected_rows(project, selection)
    truth = {i: json.loads(row["label_json"])["category"] for i, row in visible.items()}
    inputs = {i: json.loads(row["input_json"]) for i, row in visible.items()}
    settings = WindowSettings(windows=8, tune_months=1, min_test=1, min_train=1, min_tune=1)
    plan = build_windows([(i, inputs[i]["date"], truth[i]) for i in visible], settings)
    revision = str(load_registry().get(_MODEL).revision)
    entry: dict[str, JsonValue] = RunEntry(
        name="candidate",
        rung=_MODEL,
        backend="local-cuda",
        lookup_first=True,
        params={"encoder_dtype": "float16"},
    ).model_dump(mode="json")
    entry["encoder"] = {"id": _MODEL, "revision": revision, "dtype": "float16"}
    digest = settings_hash(entry)
    record = RunStore(project).create(
        _TASK,
        {
            "task": _TASK,
            "task_version": 1,
            "task_spec_hash": spec_hash(load_task_bytes(task.read_bytes(), _TASK)),
            "privacy_class": "local_only",
            "purpose": "replay",
            "serving_rung": "replay",
            "dataset_ids": [dataset],
            "dataset_hash": selection.dataset_hash,
            "settings": {**settings.model_dump(), "confirm_months": 3, "reference": "candidate"},
            "entries": [entry],
            "settings_hashes": [digest],
            "file_sha256": "a" * 64,
        },
        "synthetic",
    )
    folder = record.run_dir / "replay"
    (folder / "windows").mkdir(parents=True)
    counts: list[RowRecord] = []
    windows = plan.windows[:5]
    for window in windows:
        predictions: list[dict[str, object]] = []
        for i in window.test_ids:
            repeat = inputs[i]["description"] == "Repeat payee"
            counts.append(
                RowRecord(
                    month=window.month,
                    seed=1337,
                    truth=truth[i],
                    label=_LABELS[0],
                    confidence=1.0,
                    is_repeat=repeat,
                    filed=True,
                )
            )
            predictions.append(
                {
                    "row_id": i,
                    "month": window.month,
                    "seed": 1337,
                    "entry": "candidate",
                    "label": _LABELS[0],
                    "confidence": "1.0",
                    "filed": 1,
                    "is_repeat": int(repeat),
                }
            )
        (folder / "windows" / f"e1-{window.month}.parquet").write_bytes(
            parquet_bytes(_COLUMNS, predictions)
        )
        _head(folder / "heads" / f"e1-{window.month}" / "embedding_head", window, revision)
    months = [window.month for window in plan.windows]
    report = ReplayReport(
        run_id=record.run_id,
        task=_TASK,
        dataset_ids=[dataset],
        dataset_hash=selection.dataset_hash,
        file_sha256="a" * 64,
        reference="candidate",
        windows=8,
        tune_months=1,
        min_test=1,
        confirm_months=3,
        months=months,
        passed_over=list(plan.passed_over),
        entries=[
            ReplayEntry(
                index=1,
                name="candidate",
                rung=_MODEL,
                seed=1337,
                settings_hash=digest,
                state="succeeded",
                error_code=None,
                windows=count_rows(counts),
            )
        ],
        candidates=[],
        failures=[],
        n_settings_tried=1,
        choice=Choice(
            reason="no_candidate_qualified",
            choose_months=tuple(months[:5]),
            confirm_months=tuple(months[5:]),
            verdicts=(),
        ),
    )
    (folder / "report.json").write_text(report.model_dump_json(), encoding="utf-8")
    dataset_path = project.paths().dataset_dir(_TASK, dataset) / "rows.parquet"
    table = read_parquet(dataset_path)
    dataset_columns: dict[str, ColumnKind] = {
        column: "int64" if column == "source_row" else "string" for column in table.columns
    }
    # Any attempt to decode confirmation truth must fail, even during window planning.
    for row in table.rows:
        if json.loads(str(row["input_json"]))["date"][:7] in report.choice.confirm_months:
            row["label_json"] = "unreadable confirmation truth"
    dataset_path.write_bytes(parquet_bytes(dataset_columns, table.rows, required=True))

    previous: ReferenceType[_Predictor] | None = None

    def load_ranked(_path: Path) -> _Predictor:
        nonlocal previous
        assert previous is None or previous() is None
        predictor = _Predictor()
        previous = ref(predictor)
        return predictor

    def lock_path(_device: str) -> Path:
        return tmp_path / "device.lock"

    monkeypatch.setattr(replay_shortlist, "load_ranked_predictor", load_ranked)
    monkeypatch.setattr(replay_shortlist, "device_lock_path", lock_path, raising=False)
    args = [
        "--project",
        str(project.root),
        "--run",
        record.run_id,
        "--entry",
        "candidate",
        "--seed",
        "1337",
    ]
    return args, folder, windows, revision


def test_req_016_62_validates_selection_and_retained_predictions(
    saved: tuple[list[str], Path, tuple[Window, ...], str],
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Validate the replay, lookup and retained head against the five selection windows."""
    args, folder, windows, revision = saved
    assert replay_shortlist.main(args) == 0
    capsys.readouterr()
    path = folder / "windows" / f"e1-{windows[0].month}.parquet"
    original = path.read_bytes()
    predictions = read_parquet(original).rows
    model_row = next(row for row in predictions if row["is_repeat"] == 0)
    model_row["confidence"] = "0.999998"
    path.write_bytes(parquet_bytes(_COLUMNS, predictions))
    assert replay_shortlist.main(args) == 2
    assert capsys.readouterr().out == ""
    path.write_bytes(parquet_bytes(_COLUMNS, predictions[1:]))
    assert replay_shortlist.main(args) == 2
    path.write_bytes(original)
    head = folder / "heads" / f"e1-{windows[0].month}" / "embedding_head"
    (head / HEAD_WEIGHTS_FILE).unlink()
    assert replay_shortlist.main(args) == 2
    _head(head, windows[0], revision, dtype="float32")
    assert replay_shortlist.main(args) == 2
    result = capsys.readouterr()
    assert result.out == ""
    assert "synthetic-" not in result.err
    assert str(folder) not in result.err


def test_req_016_63_pools_and_suppresses_counts(
    saved: tuple[list[str], Path, tuple[Window, ...], str],
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Report the pooled counts and suppress small cells and complements."""
    args, _, _, _ = saved
    assert replay_shortlist.main([*args, "--isolation-tier", "T1"]) == 0
    output = capsys.readouterr().out
    report = json.loads(output)
    assert report["selection_windows"] == 5
    assert report["isolation_tier"] == "T1"
    assert report["isolation_tier_source"] == "caller_declared"
    assert report["scorer_code_hash"] == "unknown"
    assert report["scorer_code_hash_source"] == "unavailable"
    assert report["counts"] == {
        "all_rows": 35,
        "model_rows": 30,
        "top1_correct": 5,
        "top3_correct": 15,
        "top5_correct": 25,
        "recoverable_at3": 10,
        "recoverable_at5": 20,
    }
    assert "synthetic-" not in output
    assert "row_id" not in output

    class _SmallComplement:
        def predict_ranked(
            self, inputs: Sequence[Mapping[str, JsonValue]]
        ) -> list[RankedPrediction]:
            return [
                RankedPrediction(
                    (*_LABELS[:4], _LABELS[5])
                    if row["date"] == "2026-03-06"
                    else tuple(_LABELS[:5]),
                    1.0,
                    1.0,
                )
                for row in inputs
            ]

    def load_ranked(_path: Path) -> _SmallComplement:
        return _SmallComplement()

    monkeypatch.setattr(replay_shortlist, "load_ranked_predictor", load_ranked)
    assert replay_shortlist.main(args) == 0
    assert json.loads(capsys.readouterr().out)["counts"] is None
