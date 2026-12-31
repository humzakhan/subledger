"""Read saved paired monthly replay artifacts and publish local aggregates only."""

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from contextlib import nullcontext
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import cast

from pydantic import BaseModel, ConfigDict, TypeAdapter

from subledger.api.batch import EXPERIMENT_OPTIONS, RunEntry
from subledger.api.replay import ReplayEntry, ReplayReport
from subledger.api.replay_rerank import RERANK_COLUMNS, rerank_counts
from subledger.api.run import task_params
from subledger.backends.local_cpu.featurizer import row_text
from subledger.backends.proc import hold_lock
from subledger.backends.threshold import decide
from subledger.backends.torch_common.device import device_lock_path
from subledger.backends.torch_common.params import TrainingParams
from subledger.core.ids import content_id
from subledger.core.types import JsonValue
from subledger.data.materialize import select_rows, selected_rows
from subledger.replay import (
    RowRecord,
    Window,
    WindowSettings,
    build_windows,
    count_rows,
    settings_hash,
)
from subledger.replay.diagnostic_deferred import deferred_report
from subledger.replay.diagnostic_embeddings import EmbeddingCache, build_neighbours
from subledger.replay.diagnostic_filing import coverage
from subledger.replay.diagnostic_labels import analyze_windows as label_diagnostics
from subledger.replay.diagnostic_merchant import merchant_diagnostics
from subledger.replay.diagnostic_neighbours import analyze_windows as neighbour_diagnostics
from subledger.replay.diagnostic_sidecar import sidecar_readers
from subledger.replay.diagnostic_types import (
    Answers,
    DiagnosticInputs,
    EvaluationRow,
    HistoryRow,
    RerankFitCounts,
    is_publishable,
)
from subledger.replay.diagnostics import confusion, overlap, rerank_summary
from subledger.replay.errors import ReplayError
from subledger.replay.experiment import PredictionPair
from subledger.shapes.classify import payee_key
from subledger.shapes.enums import Shape
from subledger.storage.parquet import read_parquet
from subledger.storage.project import Project
from subledger.storage.runs import RunStore
from subledger.taskspec.loader import load_task_bytes, spec_hash
from subledger.taskspec.models import TaskSpec

type Predictions = Mapping[str, Mapping[str, object]]
_TABLE = TypeAdapter(dict[str, JsonValue])
_STRINGS = TypeAdapter(list[str])
_MIN_GROUP = 5
_PREDICTION_COLUMNS = (
    "row_id",
    "entry",
    "month",
    "seed",
    "label",
    "confidence",
    "filed",
    "is_repeat",
    *RERANK_COLUMNS,
)
_STATUSES = {"fitted", "insufficient_history", "insufficient_examples", "one_outcome"}
_RERANK_RECIPE = "top5_neighbour_logit_v1"
_COMBINED_RECIPE = ("frozen_cosine_v1", "rolling_logit_v1")


class _Settings(WindowSettings):
    confirm_months: int
    reference: str


class _Config(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True)

    purpose: str
    task: str
    task_version: int
    task_spec_hash: str
    privacy_class: str
    dataset_ids: list[str]
    dataset_hash: str
    file_sha256: str
    settings: _Settings
    entries: list[dict[str, JsonValue]]
    settings_hashes: list[str]


@dataclass(frozen=True, slots=True)
class _Pair:
    base: ReplayEntry
    rank: ReplayEntry
    params: dict[str, bool | int | str]
    combined: bool  # the category evidence replay of section 1.11, not the top-five rerank


@dataclass(frozen=True, slots=True)
class _Public:
    """What others can already know about a category evidence replay."""

    others: list[Answers]  # the saved answers of the entries outside the selected pair
    sidecars: list[list[frozenset[str]]]  # the row groups of each possible experiment.json


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ReplayError(message)


def _text(row: Mapping[str, object], key: str) -> str:
    value = row.get(key)
    if not isinstance(value, str):
        raise ReplayError("A saved replay field is invalid.")
    return value


def _bit(row: Mapping[str, object], key: str) -> bool:
    value = row.get(key)
    if type(value) is not int or value not in (0, 1):
        raise ReplayError("A saved replay decision is invalid.")
    return bool(value)


def _count_field(row: Mapping[str, object], key: str) -> int:
    value = row.get(key)
    if type(value) is not int or value < 0:
        raise ReplayError("A saved rerank fit count is invalid.")
    return value


def _fit_counts(predictions: Predictions) -> RerankFitCounts:
    fits = {
        RerankFitCounts(
            _text(row, "rerank_status"),
            _count_field(row, "rerank_top1_right"),
            _count_field(row, "rerank_top1_wrong"),
            _count_field(row, "rerank_outside"),
        )
        for row in predictions.values()
    }
    _require(len(fits) == 1, "A window has inconsistent rerank fit counts.")
    return next(iter(fits))


def _score(row: Mapping[str, object], key: str) -> float:
    value = float(_text(row, key))
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ReplayError("A saved replay score is invalid.")
    return value


def _evaluation(
    ref: HistoryRow,
    original: Mapping[str, object],
    rank: Mapping[str, object],
    categories: Mapping[str, int],
    *,
    combined: bool,
) -> EvaluationRow:
    before = _text(original, "label")
    after = _text(rank, "label")
    base_score = _score(original, "confidence")
    rank_score = _score(rank, "confidence")
    original_filed = _bit(original, "filed")
    reranked_filed = _bit(rank, "filed")
    route = _text(rank, "route")
    status = _text(rank, "rerank_status")
    model = route == "model"
    original_category = categories[before]
    reranked_category = categories[after]
    _require(
        route in {"model", "lookup"} and status in _STATUSES, "A saved route or fit is invalid."
    )
    _require(
        before == _text(rank, "original_label")
        and base_score == _score(rank, "original_confidence")
        and (original_category == ref.category) == _bit(rank, "original_correct")
        and (reranked_category == ref.category) == _bit(rank, "reranked_correct"),
        "The arms do not reconcile with the visible reference.",
    )
    _require(
        model or (before == after and base_score == rank_score == 1),
        "A lookup answer differs between the paired arms.",
    )
    # Category evidence changes answers without weights, and its shortlist is not saved.
    _require(
        combined
        or status == "fitted"
        or (before == after and base_score == rank_score and original_filed == reranked_filed),
        "A fallback answer differs between the paired arms.",
    )
    _require(not combined or "threshold" in rank, "A saved rerank threshold is missing.")
    cut = None
    if "threshold" in rank:
        cut = None if rank["threshold"] is None else _score(rank, "threshold")
        _require(
            reranked_filed == decide(rank_score, cut),
            "A saved filing differs from the saved rerank threshold.",
        )
    hit = _bit(rank, "top5_correct") if model and not combined else None
    _require(
        hit is not False or ref.category not in (original_category, reranked_category),
        "A correct answer is missing from the saved shortlist.",
    )
    return EvaluationRow(
        ref.row_id,
        ref.text,
        ref.category,
        original_category,
        reranked_category,
        model,
        base_score,
        rank_score,
        ref.context,
        ref.key,
        ref.merchant,
        original_filed,
        reranked_filed,
        hit,
        status == "fitted",
        cut,
    )


def aligned_window(
    reference: Mapping[str, HistoryRow],
    original: Predictions,
    reranked: Predictions,
    categories: Mapping[str, int],
    *,
    combined: bool = False,
) -> tuple[EvaluationRow, ...]:
    """Join both arms only after exact membership has been verified."""
    _require(
        reference.keys() == original.keys() == reranked.keys(),
        "Saved predictions differ from the visible window membership.",
    )
    return tuple(
        _evaluation(row, original[key], reranked[key], categories, combined=combined)
        for key, row in reference.items()
    )


def _safe_path(path: Path, root: Path) -> Path:
    real = path.resolve(strict=True)
    _require(
        real == path and real.is_relative_to(root) and path.stat().st_nlink == 1,
        "An input artifact is outside the visible project layout.",
    )
    return path


def _refuse_sidecars(folder: Path) -> None:
    """Refuse a sidecar that the deferred check does not count, without a read of it."""
    for name in ("rerank.json", "confidence.json"):
        try:
            (folder / name).lstat()
        except FileNotFoundError:  # any other error refuses the run
            continue
        raise ReplayError("The replay folder holds a sidecar that this mode does not support.")


def require_combined_run(entries: Sequence[RunEntry]) -> None:
    """Refuse a run with releases that the deferred disclosure check does not count."""
    _require(len({entry.seed for entry in entries}) == 1, "The replay holds more than one seed.")
    _require(
        sum(bool(e.category_intelligence and e.rerank_history) for e in entries) == 1,
        "The replay needs exactly one entry with both category options.",
    )
    _require(
        all(e.category_rerank is None and e.fallback_confidence is None for e in entries),
        "The replay holds an entry whose sidecar counts are not accounted for.",
    )


def _pair(config: _Config, report: ReplayReport, base: str, rank: str, seed: int) -> _Pair:
    _require(
        base != rank and len(config.entries) == len(config.settings_hashes),
        "Choose two distinct replay entries.",
    )
    by_name: dict[str, ReplayEntry] = {}
    saved: dict[str, RunEntry] = {}
    for index, raw in enumerate(config.entries, start=1):
        entry = RunEntry.model_validate(raw)
        name = entry.name or f"entry-{index}"
        if name not in (base, rank) or entry.seed != seed:
            continue
        matches = [item for item in report.entries if item.name == name and item.seed == seed]
        _require(
            name not in by_name and len(matches) == 1, "Selected entry and seed are ambiguous."
        )
        item = matches[0]
        _require(
            item.state == "succeeded"
            and item.index == index
            and item.rung == entry.rung
            and item.settings_hash == config.settings_hashes[index - 1] == settings_hash(raw),
            "Selected entry settings or status do not agree.",
        )
        by_name[name] = item
        saved[name] = entry
    _require(set(by_name) == {base, rank}, "Selected entry and seed are unavailable.")
    ordinary, rerank = saved[base], saved[rank]
    combined = rerank.experiments
    if combined:
        exclude = {"name", "category_intelligence", "category_definitions", "rerank_history"}
        matched = (
            base == config.settings.reference
            and not ordinary.experiments
            and (rerank.category_intelligence, rerank.rerank_history) == _COMBINED_RECIPE
            and ordinary.rung == "embedding_head"
            and ordinary.params.get("head", "logreg") == "logreg"
        )
        message = "The selected entries are not the reference and the combined category recipe."
        require_combined_run([RunEntry.model_validate(raw) for raw in config.entries])
    else:
        exclude = {"name", "category_rerank"}
        matched = rerank.category_rerank == _RERANK_RECIPE
        message = "The selected entries are not a matched base and category rerank."
    _require(
        matched
        and ordinary.category_rerank is None
        and ordinary.fallback_confidence is None
        and ordinary.lookup_first
        and ordinary.blend is None
        and ordinary.model_dump(exclude=exclude) == rerank.model_dump(exclude=exclude),
        message,
    )
    return _Pair(by_name[base], by_name[rank], rerank.params, combined)


def _context(inputs: Mapping[str, JsonValue], spec: TaskSpec, day: str) -> dict[str, str | int]:
    result: dict[str, str | int] = {"day": day}
    fields = spec.input_schema.get("properties")
    if not isinstance(fields, dict):
        return result
    for key in ("direction", "account_type", "currency"):
        field = fields.get(key)
        value = inputs.get(key)
        if isinstance(field, dict) and field.get("type") == "string" and isinstance(value, str):
            result[key] = value
    amount_field = fields.get("amount_minor")
    amount = inputs.get("amount_minor")
    if (
        isinstance(amount_field, dict)
        and amount_field.get("type") == "integer"
        and type(amount) is int
    ):
        result["amount_minor"] = amount
    money_fields = [
        key
        for key, value in fields.items()
        if isinstance(value, dict) and value.get("$ref") == "#/$defs/money"
    ]
    if len(money_fields) == 1 and amount_field is None and "currency" not in fields:
        money = inputs.get(money_fields[0])
        if isinstance(money, dict):
            amount, currency = money.get("amount_minor"), money.get("currency")
            if type(amount) is int and isinstance(currency, str):
                result.update(amount_minor=amount, currency=currency)
    return result


def _visible_rows(
    project: Project, spec: TaskSpec, config: _Config, categories: Mapping[str, int]
) -> dict[str, HistoryRow]:
    for dataset in config.dataset_ids:
        _safe_path(project.paths().dataset_dir(spec.name, dataset) / "rows.parquet", project.root)
    corrections = project.root / "data" / spec.name / "corrections.jsonl"
    if corrections.exists() or corrections.is_symlink():
        _safe_path(corrections, project.root)
    selection = select_rows(project, spec.name, config.dataset_ids)
    _require(
        list(selection.dataset_ids) == config.dataset_ids
        and selection.dataset_hash == config.dataset_hash,
        "The currently visible dataset does not match the saved replay.",
    )
    text_fields = _STRINGS.validate_python(spec.shape_config.get("text_fields"))
    found = selected_rows(project, selection)
    rows: dict[str, HistoryRow] = {}
    for row_id in (*selection.train_ids, *selection.dev_ids):
        inputs = _TABLE.validate_json(found[row_id]["input_json"])
        labels = _TABLE.validate_json(found[row_id]["label_json"])
        identity = content_id("row", {"i": content_id("in", inputs), "l": content_id("lb", labels)})
        _require(identity == row_id, "A visible row's content does not match its ID.")
        truth = _text(labels, str(spec.shape_config["label_field"]))
        day = date.fromisoformat(_text(inputs, str(spec.split.time_field))[:10]).isoformat()
        merchant = inputs.get(str(spec.shape_config["payee_field"]))
        raw = merchant if isinstance(merchant, str) else ""
        rows[row_id] = HistoryRow(
            row_id,
            row_text(inputs, text_fields),
            categories[truth],
            _context(inputs, spec, day),
            payee_key(raw),
            raw,
        )
    return rows


def _partition(
    rows: Sequence[Mapping[str, object]],
    pair: _Pair,
    months: list[str],
) -> dict[str, dict[str, dict[str, Mapping[str, object]]]]:
    predictions: dict[str, dict[str, dict[str, Mapping[str, object]]]] = {
        name: {month: {} for month in months} for name in (pair.base.name, pair.rank.name)
    }
    for row in rows:
        entry = _text(row, "entry")
        if entry not in predictions or row["seed"] != pair.base.seed:
            continue
        month = _text(row, "month")
        row_id = _text(row, "row_id")
        _require(
            month in predictions[entry] and row_id not in predictions[entry][month],
            "The selected replay has an unexpected month or duplicate prediction.",
        )
        predictions[entry][month][row_id] = row
    return predictions


def _check_report_counts(
    records: Sequence[tuple[str, DiagnosticInputs]],
    partitions: Mapping[str, Predictions],
    entry: ReplayEntry,
    *,
    reranked: bool,
) -> None:
    counts: list[RowRecord] = []
    for month, window in records:
        history_keys = {row.key for row in window.history if row.key}
        for row in window.evaluation:
            stored = partitions[month][row.row_id]
            repeat = row.key in history_keys
            _require(_bit(stored, "is_repeat") == repeat, "Saved repeat-payee membership differs.")
            category = row.reranked if reranked else row.original
            counts.append(
                RowRecord(
                    month=month,
                    seed=entry.seed,
                    truth=str(row.reference),
                    label=str(category),
                    confidence=_score(stored, "confidence"),
                    filed=_bit(stored, "filed"),
                    is_repeat=repeat,
                )
            )
    _require(
        count_rows(counts) == entry.windows, "Paired prediction counts disagree with the report."
    )


def _other_answers(
    rows: Sequence[Mapping[str, object]],
    entry: ReplayEntry,
    records: Sequence[tuple[str, DiagnosticInputs]],
    categories: Mapping[str, int],
) -> Answers:
    """The saved answers of another entry, checked against its counts in the report."""
    tests = {month: {row.row_id: row for row in window.evaluation} for month, window in records}
    keys = {month: {row.key for row in window.history if row.key} for month, window in records}
    answers: dict[str, tuple[int, bool]] = {}
    counts: list[RowRecord] = []
    for row in rows:
        if _text(row, "entry") != entry.name or row["seed"] != entry.seed:
            continue
        month, row_id, label = _text(row, "month"), _text(row, "row_id"), _text(row, "label")
        _require(
            row_id in tests.get(month, {}) and row_id not in answers and label in categories,
            "Another entry has an unexpected prediction.",
        )
        test = tests[month][row_id]
        repeat = test.key in keys[month]
        _require(_bit(row, "is_repeat") == repeat, "Saved repeat-payee membership differs.")
        answers[row_id] = categories[label], _bit(row, "filed")
        counts.append(
            RowRecord(
                month=month,
                seed=entry.seed,
                truth=str(test.reference),
                label=str(categories[label]),
                confidence=_score(row, "confidence"),
                filed=_bit(row, "filed"),
                is_repeat=repeat,
            )
        )
    _require(
        count_rows(counts) == entry.windows, "Another entry's predictions disagree with the report."
    )
    return answers


def _experiment_pairs(
    config: _Config, rows: Sequence[Mapping[str, object]]
) -> dict[int, PredictionPair]:
    """The pairs that the replay compares in experiment.json, by entry number."""
    entries = [RunEntry.model_validate(raw) for raw in config.entries]
    names = [entry.name or f"entry-{place}" for place, entry in enumerate(entries, start=1)]
    saved: defaultdict[tuple[object, object], list[Mapping[str, object]]] = defaultdict(list)
    for row in rows:
        saved[row["entry"], row["seed"]].append(row)
    reference = config.settings.reference
    references = {
        entry.seed: entry
        for name, entry in zip(names, entries, strict=True)
        if name == reference and not entry.experiments
    }
    omit = {"name", *EXPERIMENT_OPTIONS}
    pairs: dict[int, PredictionPair] = {}
    for index, (name, entry) in enumerate(zip(names, entries, strict=True), start=1):
        base = references.get(entry.seed)
        if (
            entry.experiments
            and base is not None
            and base.model_dump(exclude=omit) == entry.model_dump(exclude=omit)
        ):
            pairs[index] = PredictionPair(saved[reference, entry.seed], saved[name, entry.seed])
    return pairs


def _public(  # noqa: PLR0913, PLR0917 - everything that the other releases are computed from
    config: _Config,
    report: ReplayReport,
    pair: _Pair,
    rows: Sequence[Mapping[str, object]],
    plan: Sequence[Window],
    records: Sequence[tuple[str, DiagnosticInputs]],
    visible: Mapping[str, HistoryRow],
    labels: Sequence[str],
) -> _Public:
    ordered = sorted(labels)
    categories = {label: index for index, label in enumerate(ordered)}
    selected = {(pair.base.name, pair.base.seed), (pair.rank.name, pair.rank.seed)}
    others = [
        _other_answers(rows, entry, records, categories)
        for entry in report.entries
        if (entry.name, entry.seed) not in selected
    ]
    truths = {row_id: ordered[row.category] for row_id, row in visible.items()}
    # The configured order, as in the replay: its checks take the confusion cells in that order.
    sidecars = sidecar_readers(plan, truths, tuple(labels), _experiment_pairs(config, rows))
    return _Public(others, sidecars)


def _windows(
    project: Project,
    config: _Config,
    spec: TaskSpec,
    report: ReplayReport,
    pair: _Pair,
) -> tuple[list[DiagnosticInputs], _Public | None]:
    folder = project.paths().run_dir(report.run_id) / "replay"
    labels = _STRINGS.validate_python(spec.shape_config.get("labels"))
    categories = {label: index for index, label in enumerate(sorted(labels))}
    visible = _visible_rows(project, spec, config, categories)
    plan = build_windows(
        ((row.row_id, str(row.context["day"]), str(row.category)) for row in visible.values()),
        config.settings,
    )
    months = [window.month for window in plan.windows]
    _require(
        months == report.months and list(plan.passed_over) == report.passed_over,
        "The visible monthly plan differs from the saved plan.",
    )
    rows = read_parquet(
        _safe_path(folder / "predictions.parquet", project.root), _PREDICTION_COLUMNS
    ).rows
    found = _partition(rows, pair, months)
    base, rank = found[pair.base.name], found[pair.rank.name]
    windows: list[tuple[str, DiagnosticInputs]] = []
    for window in plan.windows:
        test = {key: visible[key] for key in window.test_ids}
        evaluation = aligned_window(
            test, base[window.month], rank[window.month], categories, combined=pair.combined
        )
        _require(
            not pair.combined
            or len({row.get("threshold") for row in rank[window.month].values()}) == 1,
            "A window has inconsistent saved thresholds.",
        )
        history = tuple(visible[key] for key in window.train_ids)
        fit = _fit_counts(rank[window.month])
        windows.append((window.month, DiagnosticInputs(history, evaluation, rerank_fit=fit)))
    _check_report_counts(windows, base, pair.base, reranked=False)
    _check_report_counts(windows, rank, pair.rank, reranked=True)
    if pair.combined:  # rerank.json leaves these entries out
        public = _public(config, report, pair, rows, plan.windows, windows, visible, labels)
        return [window for _, window in windows], public
    saved = _TABLE.validate_json(_safe_path(folder / "rerank.json", project.root).read_bytes())
    selected_rows_rank = [row for part in rank.values() for row in part.values()]
    produced = rerank_counts(selected_rows_rank)
    for key in ("windows", "totals"):
        parts = saved[key]
        _require(isinstance(parts, list), "Saved rerank counts have an invalid shape.")
        if isinstance(parts, list):
            filtered = [
                item
                for item in parts
                if isinstance(item, dict)
                and item.get("entry") == pair.rank.name
                and item.get("seed") == pair.rank.seed
            ]
            _require(
                filtered == produced[key], "Paired predictions disagree with saved rerank counts."
            )
    return [window for _, window in windows], None


def _read(
    project: Project, run: str, base: str, rank: str, seed: int
) -> tuple[list[DiagnosticInputs], TrainingParams, _Public | None]:
    _require(re.fullmatch(r"run_[0-9a-f]{16}", run) is not None, "The replay ID is invalid.")
    directory = project.paths().run_dir(run)
    for filename in ("config.json", "record.json"):
        _safe_path(directory / filename, project.root)
    record = RunStore(project).get(run)
    config = _Config.model_validate(record.config)
    _require(
        config.purpose == "replay" and config.task == record.task,
        "The run is not a monthly replay for this task.",
    )
    task_path = project.paths().task_dir(record.task) / "task.yaml"
    spec = load_task_bytes(_safe_path(task_path, project.root).read_bytes(), record.task)
    _require(
        spec.shape == Shape.CLASSIFY
        and spec.split.method == "time"
        and spec.name == config.task
        and spec.version == config.task_version
        and spec_hash(spec) == config.task_spec_hash
        and spec.privacy.privacy_class.value == config.privacy_class,
        "The task specification or privacy class differs from the saved replay.",
    )
    folder = directory / "replay"
    report = ReplayReport.model_validate_json(
        _safe_path(folder / "report.json", project.root).read_bytes()
    )
    saved = config.settings
    _require(
        (report.run_id, report.task, report.dataset_ids, report.dataset_hash, report.file_sha256)
        == (run, spec.name, config.dataset_ids, config.dataset_hash, config.file_sha256)
        and (
            report.windows,
            report.tune_months,
            report.min_test,
            report.confirm_months,
            report.reference,
        )
        == (
            saved.windows,
            saved.tune_months,
            saved.min_test,
            saved.confirm_months,
            saved.reference,
        ),
        "The replay report and saved configuration do not agree.",
    )
    pair = _pair(config, report, base, rank, seed)
    if pair.combined:
        _refuse_sidecars(folder)
    params = TrainingParams.model_validate(
        {
            key: value
            for key, value in (pair.params | task_params(spec)).items()
            if key in TrainingParams.model_fields
        }
    )
    windows, public = _windows(project, config, spec, report, pair)
    return windows, params, public


def _prediction_fields(
    data: Mapping[str, object], *, paired: bool, routes: bool
) -> dict[str, object]:
    """Keep original-arm and pooled results when secondary margins are withheld."""
    result: dict[str, object] = {}
    for key, value in data.items():
        if not paired and (key == "reranked" or "reranked_" in key or key.endswith("_reranked")):
            continue
        if not routes and key == "route":
            continue
        result[key] = (
            _prediction_fields(cast("dict[str, object]", value), paired=paired, routes=routes)
            if isinstance(value, dict)
            else value
        )
    return result


def _aggregate(windows: Sequence[DiagnosticInputs], *, minimum: int) -> dict[str, object]:
    evaluation = tuple(row for window in windows for row in window.evaluation)
    rerank, rerank_masks = rerank_summary(evaluation, min_group=minimum)
    paired = bool(rerank_masks)
    route_counts = Counter((row.model_routed, row.original == row.reference) for row in evaluation)
    routes = all(is_publishable(n, minimum) for n in route_counts.values())
    if not paired or not routes:
        # Collaborator sections must not even use the withheld arm to choose
        # which original metrics to suppress.
        source = [
            replace(
                window,
                evaluation=tuple(
                    replace(
                        row,
                        reranked=row.reranked if paired else row.original,
                        reranked_score=row.reranked_score if paired else None,
                        reranked_filed=paired and row.reranked_filed,
                        model_routed=not routes or row.model_routed,
                    )
                    for row in window.evaluation
                ),
            )
            for window in windows
        ]
    else:
        source = windows
    merchants = merchant_diagnostics(source, min_group=minimum)
    labels = label_diagnostics(source, min_group=minimum)
    neighbours = neighbour_diagnostics(source, min_group=minimum)
    masks = {**labels.masks, **neighbours.masks, **merchants.masks}
    if routes:
        masks.update(rerank_masks)
    if not paired:
        masks = {key: value for key, value in masks.items() if not key.endswith("_reranked")}
    model = tuple(row for row in evaluation if row.model_routed)
    scope = model if routes else evaluation
    confusion_report = {
        key: value
        for key, value in confusion(scope, min_group=minimum).items()
        if paired or key == "original"
    }
    fits = [window.rerank_fit for window in windows if window.rerank_fit is not None]
    fit_outcomes = {
        "shortlisted_top1_right": sum(fit.top1_right for fit in fits),
        "shortlisted_top1_wrong": sum(fit.top1_wrong for fit in fits),
        "outside_shortlist": sum(fit.outside for fit in fits),
    }
    safe_fit_outcomes = all(is_publishable(n, minimum) for n in fit_outcomes.values())
    merchant_report = _prediction_fields(merchants.aggregates, paired=paired, routes=routes)
    scope_ids = frozenset(row.row_id for row in scope)
    original_right = frozenset(row.row_id for row in scope if row.original == row.reference)
    margins = [original_right, scope_ids - original_right]
    if paired:
        reranked_right = frozenset(row.row_id for row in scope if row.reranked == row.reference)
        margins.extend((reranked_right, scope_ids - reranked_right))
    overlap_report = overlap(scope_ids, masks, min_group=minimum, margins=margins)
    return {
        "windows": len(windows),
        "evaluation_rows": len(evaluation),
        "rerank_fit": {
            "fallback_windows": sum(fit.status != "fitted" for fit in fits),
            "fitted_windows": sum(fit.status == "fitted" for fit in fits),
            "fit_example_exposures": fit_outcomes if safe_fit_outcomes else None,
        },
        "merchant": merchant_report if routes else None,
        "merchant_pooled": merchant_report if not routes else None,
        "label_and_training_support": _prediction_fields(
            labels.aggregates,
            paired=paired,
            routes=routes,
        ),
        "neighbours_and_context": _prediction_fields(
            neighbours.aggregates,
            paired=paired,
            routes=routes,
        ),
        "confusion_model_routed": confusion_report if routes else None,
        "confusion_pooled": confusion_report if not routes else None,
        "potential_fix_overlap_model_routed": overlap_report if routes else None,
        "potential_fix_overlap_pooled": overlap_report if not routes else None,
        "rerank": rerank if routes else None,
        "paired_prediction_margins": "available" if paired else "suppressed",
        "filing_all": coverage(windows, min_group=minimum, include_reranked=paired),
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--original", required=True)
    parser.add_argument("--reranked", required=True)
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--encoder", type=Path, help="Existing cached encoder directory")
    parser.add_argument("--device", choices=("cpu", "cuda", "mps"), default="cpu")
    parser.add_argument("--expect-rows", type=int)
    parser.add_argument("--expect-model-rows", type=int)
    parser.add_argument("--min-group", type=int, default=_MIN_GROUP)
    parser.add_argument(
        "--isolation-tier", choices=("T0", "T1", "T2", "unknown"), default="unknown"
    )
    parser.add_argument("--scorer-hash", default="unknown")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        _require(args.min_group >= _MIN_GROUP, "The publication minimum is five rows.")
        _require(
            args.scorer_hash == "unknown"
            or re.fullmatch(r"[0-9a-f]{64}", args.scorer_hash) is not None,
            "The scorer hash must be a SHA-256 digest or unknown.",
        )
        project = Project.open_visible(args.project)
        windows, params, public = _read(project, args.run, args.original, args.reranked, args.seed)
        combined = public is not None
        _require(
            not combined or args.encoder is None,
            "The category evidence replay takes no encoder.",
        )
        _require(
            not combined or args.min_group == _MIN_GROUP,
            "The category evidence replay has a fixed publication minimum of five rows.",
        )
        total = sum(len(window.evaluation) for window in windows)
        model = sum(row.model_routed for window in windows for row in window.evaluation)
        _require(
            args.expect_rows in (None, total) and args.expect_model_rows in (None, model),
            "The selected replay does not have the expected test and model-routed counts.",
        )
        if args.encoder is not None:
            cache = EmbeddingCache()
            lock = (
                hold_lock(device_lock_path(args.device), wait_seconds=math.inf)
                if args.device == "cuda"
                else nullcontext()
            )
            with lock:
                windows = [
                    replace(
                        window,
                        neighbours=build_neighbours(
                            window,
                            args.encoder,
                            top_k=20,
                            device=args.device,
                            max_length=params.max_length,
                            batch_size=params.batch_size,
                            cache=cache,
                        ),
                    )
                    for window in windows
                ]
        sections = (
            {
                "windows": len(windows),
                "evaluation_rows": total,
                **deferred_report(windows, others=public.others, sidecars=public.sidecars),
            }
            if public is not None
            else _aggregate(windows, minimum=args.min_group)
        )
        result = {
            "schema_version": 1,
            "evidence": "exploratory_deferred_replay" if combined else "descriptive_monthly_replay",
            "isolation_tier": args.isolation_tier,
            "scorer_code_hash": args.scorer_hash,
            "min_group": args.min_group,
            **sections,
        }
        payload = json.dumps(result, sort_keys=True, allow_nan=False)
    except ReplayError as err:
        # Only this tool's fixed refusal messages may reach either stream. Downstream
        # ReplayError instances also use fixed messages by contract.
        sys.stderr.write(f"{err.code}: {err}\n")
        return 2
    except Exception:  # noqa: BLE001 - validation, decoder and ML errors can quote private values
        sys.stderr.write("E_VALIDATION: A visible replay input could not be read or validated.\n")
        return 2
    sys.stdout.write(payload + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
