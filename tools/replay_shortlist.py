"""Measure retained frozen-head shortlists on five saved replay selection windows."""

import argparse
import gc
import json
import math
import re
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import duckdb
from pydantic import BaseModel, ConfigDict, TypeAdapter

from subledger.api.batch import RunEntry
from subledger.api.replay import ReplayEntry, ReplayReport
from subledger.api.run import task_params
from subledger.backends.base import DECISION_FILE, MANIFEST_FILE, ArtifactManifest, verify_manifest
from subledger.backends.confidence import RankedPrediction, load_ranked_predictor
from subledger.backends.local_cpu.baselines import PayeeFile, build_payee_lookup, payee_of
from subledger.backends.lookup_first import LOOKUP_CONFIDENCE
from subledger.backends.predictions import DEV_PREDICTIONS_FILE
from subledger.backends.proc import hold_lock
from subledger.backends.rows import LabelledRow
from subledger.backends.threshold import decide, select_threshold
from subledger.backends.torch_common.device import device_lock_path
from subledger.backends.torch_common.embedding import HEAD_WEIGHTS_FILE
from subledger.backends.torch_common.method import CONFIG_FILE, ModelConfig
from subledger.backends.torch_common.params import EmbeddingParams
from subledger.core import JsonValue, content_id, sha256_file
from subledger.data.corrections import read_corrections
from subledger.data.materialize import select_rows
from subledger.registry.loader import COMMIT, load_registry
from subledger.registry.models import ModelKind
from subledger.replay import (
    RowRecord,
    Window,
    WindowSettings,
    build_windows,
    count_rows,
    settings_hash,
)
from subledger.replay.diagnostic_types import is_publishable
from subledger.replay.errors import ReplayError
from subledger.shapes.enums import Shape
from subledger.storage.parquet import read_parquet
from subledger.storage.project import Project
from subledger.storage.runs import RunStore
from subledger.taskspec.loader import load_task_bytes, spec_hash
from subledger.taskspec.models import TaskSpec

_SELECTION_WINDOWS = 5
_TOP3 = 3
_TOP5 = 5
_MIN_GROUP = 5
_OBJECT = TypeAdapter(dict[str, JsonValue])
_STRINGS = TypeAdapter(list[str])
_PREFIX_ROWS = TypeAdapter(list[tuple[str, str, str]])
_GLOB_ESCAPES = str.maketrans({"[": "[[]", "*": "[*]", "?": "[?]"})


class _Settings(WindowSettings):
    confirm_months: int
    reference: str


class _Config(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)

    purpose: Literal["replay"]
    task: str
    task_version: int
    task_spec_hash: str
    privacy_class: str
    dataset_ids: list[str]
    dataset_hash: str
    settings: _Settings
    entries: list[dict[str, JsonValue]]
    settings_hashes: list[str]
    file_sha256: str


class _Encoder(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    id: str
    revision: str
    dtype: Literal["float16"]


class _SavedPrediction(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    row_id: str
    month: str
    entry: str
    seed: int
    label: str
    confidence: str
    filed: Literal[0, 1]
    is_repeat: Literal[0, 1]

    def score(self) -> float:
        score = float(self.confidence)
        _require(0 <= score <= 1, "A saved confidence is invalid.")
        return score


_PREDICTIONS = TypeAdapter(list[_SavedPrediction])


@dataclass(frozen=True, slots=True)
class _Candidate:
    entry: ReplayEntry
    encoder: _Encoder
    params: EmbeddingParams
    labels: list[str]


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise ReplayError(reason)


def _visible_file(path: Path, root: Path) -> Path:
    _require(
        path.resolve(strict=True) == path
        and path.is_relative_to(root)
        and path.is_file()
        and path.stat().st_nlink == 1,
        "A required file is outside the visible replay layout.",
    )
    return path


def _candidate(
    config: _Config, report: ReplayReport, name: str, seed: int, spec: TaskSpec
) -> _Candidate:
    matches = [entry for entry in report.entries if (entry.name, entry.seed) == (name, seed)]
    _require(len(matches) == 1, "The saved entry and seed are missing or ambiguous.")
    saved = matches[0]
    _require(
        saved.state == "succeeded"
        and saved.error_code is None
        and 0 < saved.index <= len(config.entries) == len(config.settings_hashes),
        "The saved entry is incomplete.",
    )
    raw = config.entries[saved.index - 1]
    encoder = _Encoder.model_validate(raw.get("encoder"))
    entry = RunEntry.model_validate({key: value for key, value in raw.items() if key != "encoder"})
    _require(
        (entry.name or f"entry-{saved.index}", entry.seed, entry.rung) == (name, seed, saved.rung)
        and settings_hash(raw) == saved.settings_hash == config.settings_hashes[saved.index - 1]
        and entry.backend == "local-cuda"
        and entry.lookup_first
        and not entry.experiments
        and entry.agreement is None
        and entry.blend is None
        and entry.category_rerank is None
        and entry.fallback_confidence is None,
        "The entry is not an ordinary saved lookup-first benchmark.",
    )
    model_id = "qwen3-embedding-0.6b" if entry.rung == "embedding_head" else entry.rung
    model = load_registry().resolve_for_job(encoder.id)
    params = EmbeddingParams.model_validate({**entry.params, **task_params(spec)})
    _require(
        model_id == encoder.id
        and model.kind == ModelKind.EMBEDDING
        and COMMIT.fullmatch(encoder.revision) is not None
        and model.revision == encoder.revision
        and params.encoder_dtype == encoder.dtype
        and params.head == "logreg"
        and params.encoder_revision in (None, encoder.revision),
        "The saved encoder or head settings differ from the pinned benchmark.",
    )
    return _Candidate(saved, encoder, params, _STRINGS.validate_json(params.labels_json))


def _rows(
    project: Project,
    spec: TaskSpec,
    config: _Config,
    candidate: _Candidate,
    cutoff: str,
) -> dict[str, LabelledRow]:
    paths: dict[str, Path] = {}
    for dataset in config.dataset_ids:
        _require(re.fullmatch(r"ds_[0-9a-f]{16}", dataset) is not None, "A dataset ID is invalid.")
        paths[dataset] = _visible_file(
            project.paths().dataset_dir(spec.name, dataset) / "rows.parquet", project.root
        )
    corrections = project.root / "data" / spec.name / "corrections.jsonl"
    if corrections.exists() or corrections.is_symlink():
        _visible_file(corrections, project.root)
    selection = select_rows(project, spec.name, config.dataset_ids)
    _require(
        list(selection.dataset_ids) == config.dataset_ids
        and selection.dataset_hash == config.dataset_hash,
        "The visible dataset has changed since the replay.",
    )
    ids = set(selection.train_ids) | set(selection.dev_ids)
    time_field = str(spec.split.time_field)
    pointer = "/" + time_field.replace("~", "~0").replace("/", "~1")
    # Apply the date boundary before projecting label JSON into the diagnostic.
    with duckdb.connect() as connection:
        connection.execute("SET allowed_paths = ?", [[str(path) for path in paths.values()]])
        connection.execute("SET enable_external_access = false")
        found = _PREFIX_ROWS.validate_python(
            connection.execute(
                """
            SELECT row_id, input_json, label_json
            FROM read_parquet(?, filename = true)
            WHERE row_id IN (SELECT unnest(?::VARCHAR[])) AND split IN ('train', 'dev')
              AND left(json_extract_string(input_json, ?), 7) <= ?
            ORDER BY row_id, filename
            """,
                [
                    [str(path).translate(_GLOB_ESCAPES) for path in paths.values()],
                    sorted(ids),
                    pointer,
                    cutoff,
                ],
            ).fetchall()
        )
    _require(
        all(sha256_file(paths[dataset]) == digest for dataset, digest in selection.rows_sha256),
        "A visible dataset changed while the replay was read.",
    )
    prefix = {row_id: (inputs, labels) for row_id, inputs, labels in found}
    for correction in read_corrections(project, spec.name):
        if correction.row_id in ids and correction.row_id not in prefix:
            inputs = _OBJECT.validate_json(correction.input_json)
            if str(inputs[time_field])[:7] <= cutoff:
                prefix[correction.row_id] = (correction.input_json, correction.label_json)
    rows: dict[str, LabelledRow] = {}
    for row_id, (input_json, label_json) in prefix.items():
        inputs = _OBJECT.validate_json(input_json)
        labels = _OBJECT.validate_json(label_json)
        identity = content_id("row", {"i": content_id("in", inputs), "l": content_id("lb", labels)})
        truth = labels.get(candidate.params.label_field)
        if identity != row_id or not isinstance(truth, str) or truth not in candidate.labels:
            raise ReplayError("A visible row does not match its identity or task.")
        rows[row_id] = LabelledRow(row_id, inputs, truth)
    return rows


def _selection_months(settings: _Settings, report: ReplayReport) -> tuple[str, ...]:
    months = tuple(report.months)
    _require(
        (
            report.windows,
            report.tune_months,
            report.min_test,
            report.confirm_months,
            report.reference,
        )
        == (
            settings.windows,
            settings.tune_months,
            settings.min_test,
            settings.confirm_months,
            settings.reference,
        )
        and settings.confirm_months >= 1
        and len(months) == settings.windows == _SELECTION_WINDOWS + settings.confirm_months
        and tuple(sorted(set(months))) == months
        and all(re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month) for month in months)
        and report.choice.choose_months == months[:_SELECTION_WINDOWS]
        and report.choice.confirm_months == months[_SELECTION_WINDOWS:],
        "The saved selection does not match the five earlier visible windows.",
    )
    return months[:_SELECTION_WINDOWS]


def _selection_windows(
    rows: Mapping[str, LabelledRow],
    spec: TaskSpec,
    report: ReplayReport,
    settings: _Settings,
    months: tuple[str, ...],
) -> tuple[Window, ...]:
    plan = build_windows(
        [
            (key, str(row.inputs[str(spec.split.time_field)]), row.label)
            for key, row in rows.items()
        ],
        WindowSettings(
            windows=_SELECTION_WINDOWS,
            tune_months=settings.tune_months,
            min_test=settings.min_test,
            min_train=settings.min_train,
            min_tune=settings.min_tune,
        ),
    )
    _require(
        tuple(window.month for window in plan.windows) == months
        and list(plan.passed_over)
        == [month for month in report.passed_over if month.month <= months[-1]],
        "The visible rows do not match the saved selection windows.",
    )
    return plan.windows


def _head(
    folder: Path, window: Window, candidate: _Candidate, labels: set[str]
) -> tuple[Path, ModelConfig]:
    saved = folder / "heads" / f"e{candidate.entry.index}-{window.month}"
    _require(not any(saved.parent.glob(f"{saved.name}.*")), "A retained head has multiple copies.")
    head = saved / "embedding_head"
    manifest_path = _visible_file(head / MANIFEST_FILE, folder)
    manifest = ArtifactManifest.model_validate_json(manifest_path.read_bytes())
    names = {item.path for item in manifest.files}
    expected = content_id("dh", {"train": list(window.train_ids), "dev": list(window.tune_ids)})
    _require(
        manifest.method == "embedding_head"
        and manifest.predictor == "local-cuda"
        and manifest.adapter_format == "safetensors"
        and manifest.output_kind == "label"
        and not manifest.members
        and len(names) == len(manifest.files)
        and {CONFIG_FILE, HEAD_WEIGHTS_FILE} <= names
        and names <= {CONFIG_FILE, HEAD_WEIGHTS_FILE, DEV_PREDICTIONS_FILE, DECISION_FILE}
        and manifest.base_model == candidate.encoder.id
        and manifest.labels == candidate.labels
        and manifest.label_field == candidate.params.label_field
        and manifest.seeds.get("seed") == candidate.entry.seed
        and manifest.trained_on.get("dataset_hash") == expected
        and manifest.trained_on.get("n_train") == len(window.train_ids)
        and manifest.trained_on.get("n_dev") == len(window.tune_ids),
        "A retained head manifest does not match its replay window.",
    )
    for name in names:
        _visible_file(head / name, folder)
    verify_manifest(head)
    config = ModelConfig.model_validate_json((head / CONFIG_FILE).read_bytes())
    _require(
        (config.base_model, config.revision, config.dtype)
        == (candidate.encoder.id, candidate.encoder.revision, candidate.encoder.dtype)
        and not config.four_bit
        and config.head is None
        and config.vector_labels is None
        and config.neighbours_k is None
        and config.instruction is None
        and config.classes == [label for label in candidate.labels if label in labels]
        and config.text_fields == candidate.params.text_fields.split(",")
        and config.max_length == candidate.params.max_length
        and config.batch_size == candidate.params.batch_size,
        "A retained head does not match the recorded encoder or head settings.",
    )
    return head, config


def _lookup_answer(lookup: PayeeFile, row: LabelledRow) -> tuple[str, float]:
    item = lookup.entries.get(payee_of(row.inputs, lookup.payee_field))
    return (lookup.fallback, 0.0) if item is None else (item.label, item.num / item.den)


def _aligned(label: str, confidence: float, saved: _SavedPrediction) -> None:
    _require(
        saved.label == label
        and 0 <= confidence <= 1
        and math.isclose(confidence, saved.score(), rel_tol=0, abs_tol=1e-6),
        "An answer does not match the saved top label and confidence.",
    )


type _Cell = Literal["lookup_right", "lookup_wrong", "top1", "top3_only", "top5_only", "outside"]


def _rank(head: Path, routed: Sequence[LabelledRow]) -> list[RankedPrediction]:
    with hold_lock(device_lock_path("cuda")) as taken:
        _require(taken, "The local CUDA device is in use.")
        predictor = None
        try:
            predictor = load_ranked_predictor(head)
            return predictor.predict_ranked([row.inputs for row in routed])
        finally:
            del predictor
            gc.collect()
            torch = sys.modules.get("torch")
            if torch is not None and torch.cuda.is_initialized():
                torch.cuda.empty_cache()


def _window(
    folder: Path,
    window: Window,
    candidate: _Candidate,
    rows: Mapping[str, LabelledRow],
) -> Counter[_Cell]:
    entry = candidate.entry
    prediction_file = folder / "windows" / f"e{entry.index}-{window.month}.parquet"
    saved = _PREDICTIONS.validate_python(read_parquet(_visible_file(prediction_file, folder)).rows)
    by_id = {item.row_id: item for item in saved}
    _require(
        len(saved) == len(by_id)
        and by_id.keys() == set(window.test_ids)
        and all(
            (item.entry, item.month, item.seed) == (entry.name, window.month, entry.seed)
            for item in saved
        ),
        "The saved prediction rows do not match the selection window.",
    )
    train = [rows[key] for key in window.train_ids]
    field = candidate.params.payee_field
    lookup = build_payee_lookup([(row.inputs, row.label) for row in train], candidate.labels, field)
    tune = [rows[key] for key in window.tune_ids]
    outcomes = [
        (confidence, label == row.label)
        for row in tune
        for label, confidence in [_lookup_answer(lookup, row)]
    ]
    cut = select_threshold(outcomes, candidate.params.max_accepted_error)
    counts: Counter[_Cell] = Counter()
    routed: list[LabelledRow] = []
    records: list[RowRecord] = []
    for row_id in window.test_ids:
        row, stored = rows[row_id], by_id[row_id]
        label, confidence = _lookup_answer(lookup, row)
        if decide(confidence, cut):
            _aligned(label, LOOKUP_CONFIDENCE, stored)
            counts["lookup_right" if label == row.label else "lookup_wrong"] += 1
        else:
            routed.append(row)
        repeat = payee_of(row.inputs, field) in lookup.entries
        _require(stored.is_repeat == repeat, "The saved repeat-payee membership differs.")
        records.append(
            RowRecord(
                month=window.month,
                seed=entry.seed,
                truth=row.label,
                label=stored.label,
                confidence=stored.score(),
                filed=bool(stored.filed),
                is_repeat=repeat,
            )
        )
    _require(
        count_rows(records) == [counts for counts in entry.windows if counts.month == window.month],
        "The saved selection counts differ from the replay report.",
    )
    head, config = _head(folder, window, candidate, {row.label for row in train})
    if routed:
        answers = _rank(head, routed)
        classes = set(config.classes)
        for row, answer in zip(routed, answers, strict=True):
            _require(
                len(set(answer.labels)) == len(answer.labels) == min(_TOP5, len(classes))
                and set(answer.labels) <= classes,
                "The retained head returned an invalid shortlist.",
            )
            _aligned(answer.labels[0], answer.confidence, by_id[row.row_id])
            if row.label == answer.labels[0]:
                counts["top1"] += 1
            elif row.label in answer.labels[:_TOP3]:
                counts["top3_only"] += 1
            elif row.label in answer.labels:
                counts["top5_only"] += 1
            else:
                counts["outside"] += 1
    return counts


def _counts(counts: Counter[_Cell]) -> dict[str, int] | None:
    if not all(is_publishable(count, _MIN_GROUP) for count in counts.values()):
        return None
    top1 = counts["top1"]
    recoverable3 = counts["top3_only"]
    recoverable5 = recoverable3 + counts["top5_only"]
    top5 = top1 + recoverable5
    return {
        "all_rows": counts.total(),
        "model_rows": top5 + counts["outside"],
        "top1_correct": top1,
        "top3_correct": top1 + recoverable3,
        "top5_correct": top5,
        "recoverable_at3": recoverable3,
        "recoverable_at5": recoverable5,
    }


def _read(project: Project, run: str, name: str, seed: int) -> dict[str, int] | None:
    _require(re.fullmatch(r"run_[0-9a-f]{16}", run) is not None, "The replay ID is invalid.")
    directory = project.paths().run_dir(run)
    for filename in ("config.json", "record.json"):
        _visible_file(directory / filename, project.root)
    record = RunStore(project).get(run)
    config = _Config.model_validate(record.config)
    task_path = project.paths().task_dir(record.task) / "task.yaml"
    spec = load_task_bytes(_visible_file(task_path, project.root).read_bytes(), record.task)
    _require(
        spec.shape == Shape.CLASSIFY
        and spec.split.method == "time"
        and (
            record.task,
            spec.name,
            spec.version,
            spec_hash(spec),
            spec.privacy.privacy_class.value,
        )
        == (
            config.task,
            config.task,
            config.task_version,
            config.task_spec_hash,
            config.privacy_class,
        ),
        "The current task differs from the saved replay.",
    )
    folder = directory / "replay"
    report = ReplayReport.model_validate_json(
        _visible_file(folder / "report.json", project.root).read_bytes()
    )
    _require(
        (report.run_id, report.task, report.dataset_ids, report.dataset_hash, report.file_sha256)
        == (run, config.task, config.dataset_ids, config.dataset_hash, config.file_sha256),
        "The replay report differs from the saved configuration.",
    )
    candidate = _candidate(config, report, name, seed, spec)
    months = _selection_months(config.settings, report)
    rows = _rows(project, spec, config, candidate, months[-1])
    counts: Counter[_Cell] = Counter()
    for window in _selection_windows(rows, spec, report, config.settings, months):
        counts.update(_window(folder, window, candidate, rows))
    return _counts(counts)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--entry", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument(
        "--isolation-tier", choices=("T0", "T1", "T2", "unknown"), default="unknown"
    )
    parser.add_argument("--scorer-hash", default="unknown")
    args = parser.parse_args(argv)
    try:
        _require(
            args.scorer_hash == "unknown"
            or re.fullmatch(r"[0-9a-f]{64}", args.scorer_hash) is not None,
            "The scorer hash must be a SHA-256 digest or unknown.",
        )
        counts = _read(Project.open_visible(args.project), args.run, args.entry, args.seed)
    except ReplayError as err:
        sys.stderr.write(f"{err.code}: {err}\n")
        return 2
    except Exception:  # noqa: BLE001 - downstream errors may quote private values or paths
        sys.stderr.write("E_VALIDATION: A retained replay input could not be read or validated.\n")
        return 2
    sys.stdout.write(
        json.dumps(
            {
                "schema_version": 1,
                "evidence": "exploratory_replay_shortlist",
                "isolation_tier": args.isolation_tier,
                "isolation_tier_source": "unavailable"
                if args.isolation_tier == "unknown"
                else "caller_declared",
                "scorer_code_hash": args.scorer_hash,
                "scorer_code_hash_source": "unavailable"
                if args.scorer_hash == "unknown"
                else "caller_declared",
                "selection_windows": _SELECTION_WINDOWS,
                "counts": counts,
            },
            sort_keys=True,
        )
        + "\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
