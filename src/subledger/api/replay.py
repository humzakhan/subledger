"""`replay run` and `replay show`: a fixed list of candidates over past months (SPEC-016).

The rows are the train and dev rows of `select_rows`. Windows, counts and the choice are the pure
functions of `subledger.replay`. The result holds counts, names and ids only, never row text.
"""

import gc
import json
import os
import shutil
import sys
import time
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from functools import partial
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

from subledger.api.batch import (
    AGREEMENT_OPTIONS,
    EXPERIMENT_OPTIONS,
    REPLAY_ONLY,
    RunEntry,
    entry_request,
    read_entries,
)
from subledger.api.context import (
    bound_controls,
    isolation_tier,
    load_task,
    open_project,
    run_of_task,
)
from subledger.api.replay_agreement import (
    AGREEMENT_COLUMNS,
    AgreementPrediction,
    HeadStore,
    agreement_summary,
    predict_agreement_window,
    require_linear_heads,
    require_references,
    with_companion,
)
from subledger.api.replay_confidence import (
    CONFIDENCE_COLUMNS,
    ConfidencePrediction,
    confidence_counts,
    fit_window,
    predict_window,
    tune_threshold,
)
from subledger.api.replay_dedicated_rerank import (
    DEDICATED_COLUMNS,
    plan_dedicated_reranker,
    predict_dedicated_window,
)
from subledger.api.replay_experiment import ExperimentWindow
from subledger.api.replay_prediction_evidence import (
    CapturedReplayEvidence,
    DiagnosticRow,
    ReplayEvidenceCapture,
    WindowPredictionEvidence,
    diagnose_selection,
)
from subledger.api.replay_rerank import (
    RERANK_COLUMNS,
    RerankPrediction,
    fit_rerank_window,
    predict_rerank_window,
    rerank_counts,
    tune_rerank_threshold,
)
from subledger.api.replay_rerank_confidence import (
    Calibrate,
    EvidenceConfidence,
    evidence_examples,
)
from subledger.api.run import (
    Prepared,
    Step,
    is_embedding_benchmark,
    prepare_run,
    task_params,
    train_steps,
)
from subledger.backends.category_evidence import CategoryEvidence
from subledger.backends.confidence import CorrectnessFit
from subledger.backends.dedicated_rerank import RERANK_OPTION
from subledger.backends.local_cpu.train import require_sklearn
from subledger.backends.lookup_first import PAYEE_LOOKUP
from subledger.backends.registry import load_predictor
from subledger.backends.rerank import ExampleIndex, RerankExample, RerankFit, fit_rerank
from subledger.backends.rerank_confidence import EvidenceExample
from subledger.backends.rows import LabelledRow
from subledger.backends.threshold import decide, load_decision
from subledger.core.errors import ErrorCode, OpFailure, SubledgerError
from subledger.core.fsio import atomic_write_bytes, atomic_write_text
from subledger.core.ids import canonical_json, content_id, sha256_bytes
from subledger.core.inputs import open_caller_file
from subledger.core.operation import OpResult
from subledger.core.types import JsonValue
from subledger.data.materialize import materialize, select_rows, selected_rows
from subledger.data.models import Selection
from subledger.registry.models import ModelEntry
from subledger.replay import (
    Choice,
    PassedMonth,
    PooledCounts,
    ReplayError,
    RowRecord,
    Window,
    WindowCounts,
    WindowSettings,
    build_windows,
    choose,
    count_rows,
    pool_seeds,
    pooled_counts,
    settings_hash,
)
from subledger.replay.confidence import (
    InnerSplit,
    history_windows,
    inner_split,
    rolling_splits,
)
from subledger.replay.diagnostic_disclosure import Group
from subledger.replay.experiment import PredictionPair, compare_experiment
from subledger.shapes.classify import payee_key
from subledger.shapes.configs import strings
from subledger.shapes.enums import Shape
from subledger.shapes.registry import require_implemented
from subledger.storage.parquet import ColumnKind, parquet_bytes, read_parquet
from subledger.storage.project import Project
from subledger.storage.records import FrozenControls
from subledger.storage.runs import RunRecord, RunStore
from subledger.taskspec.loader import spec_hash
from subledger.taskspec.models import TaskSpec

__all__ = [
    "ReplayCandidate",
    "ReplayEntry",
    "ReplayEvidenceCapture",
    "ReplayFailure",
    "ReplayReport",
    "ReplayRunRequest",
    "ReplayShowRequest",
    "run_replay",
    "show_replay",
]

_PURPOSE = "replay"
_COLUMNS: dict[str, ColumnKind] = {
    "row_id": "string",
    "entry": "string",
    "month": "string",
    "seed": "int64",
    "label": "string",
    "confidence": "string",  # `repr` of the float, so that it reads back exactly
    "filed": "int64",
    "is_repeat": "int64",
}


class ReplayRunRequest(BaseModel):
    """`replay.run` input. The file is a batch file, and its entries are the candidates."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    task: str
    dataset: list[str] = Field(validation_alias=AliasChoices("dataset", "datasets"))
    file: Path
    windows: int = Field(default=8, ge=2)
    tune_months: int = Field(default=2, ge=1)
    min_test: int = Field(default=50, ge=1)
    confirm_months: int = Field(default=3, ge=1)
    reference: str | None = None  # default: the first entry
    resume: str | None = None  # a run id of an earlier, unfinished replay
    keep_heads: bool = False  # not a setting: it changes no prediction
    project: Path | None = None


class ReplayShowRequest(BaseModel):
    """`replay.show` input."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    run: str
    project: Path | None = None


class ReplayEntry(BaseModel):
    """One entry of the file. `windows` holds the months that were finished."""

    index: int  # the place in the file, from 1
    name: str
    rung: str
    seed: int
    settings_hash: str
    state: Literal["succeeded", "failed"]
    error_code: str | None
    windows: list[WindowCounts]


class ReplayCandidate(BaseModel):
    """The entries of one name, their seeds pooled."""

    name: str
    windows: list[WindowCounts]
    pooled: PooledCounts


class ReplayFailure(BaseModel):
    index: int
    name: str
    month: str
    error_code: str


class ReplayReport(BaseModel):
    run_id: str
    task: str
    dataset_ids: list[str]
    dataset_hash: str
    file_sha256: str
    reference: str
    windows: int
    tune_months: int
    min_test: int
    confirm_months: int
    months: list[str]
    passed_over: list[PassedMonth]
    entries: list[ReplayEntry]
    candidates: list[ReplayCandidate]
    failures: list[ReplayFailure]
    n_settings_tried: int  # different settings ever replayed on this task, these included
    choice: Choice


@dataclass(frozen=True, slots=True)
class _Row:
    inputs: dict[str, JsonValue]
    day: str
    truth: str
    key: str  # the normalised group key


@dataclass(frozen=True, slots=True)
class _Candidate:
    index: int
    name: str
    entry: RunEntry
    ready: Prepared
    settings: str
    history: dict[InnerSplit, list[RerankExample]] = field(
        default_factory=dict[InnerSplit, list[RerankExample]]
    )
    companion: Step | None = None  # the second model of an agreement entry
    dedicated: ModelEntry | None = None  # the optional dedicated reranker
    heads: HeadStore | None = None  # set by `--keep-heads`
    evidence: dict[str, WindowPredictionEvidence | None] | None = None
    fitted: EvidenceConfidence | None = None  # set for `rerank_confidence`

    @property
    def calibrates(self) -> bool:
        return self.entry.fallback_confidence is not None

    @property
    def reranks(self) -> bool:
        return self.entry.category_rerank == "top5_neighbour_logit_v1"

    @property
    def head_folders(self) -> list[str]:
        """The artifact folders of the fitted models that `--keep-heads` copies."""
        second = [self.companion.folder] if self.companion else []
        return [self.ready.models[0].folder, *second]

    @property
    def columns(self) -> dict[str, ColumnKind]:
        """The columns of this candidate's prediction rows."""
        return (
            _COLUMNS
            | (CONFIDENCE_COLUMNS if self.calibrates else {})
            | (RERANK_COLUMNS if self.reranks or self.entry.experiments else {})
            | (AGREEMENT_COLUMNS if self.companion else {})
            | (DEDICATED_COLUMNS if self.dedicated else {})
        )


def _entry_config(
    entry: RunEntry, model: Step | None = None, dedicated: ModelEntry | None = None
) -> dict[str, JsonValue]:
    # Old runs recorded all of the other defaults, including their null values.
    excluded = {key for key in REPLAY_ONLY if getattr(entry, key) is None}
    config: dict[str, JsonValue] = entry.model_dump(mode="json", exclude=excluded)
    if model is not None and "encoder_revision" in model.params:
        config["encoder"] = {
            "id": model.base_model,
            "revision": model.params["encoder_revision"],
            "dtype": model.params["encoder_dtype"],
        }
    if dedicated is not None:
        config["reranker"] = {
            "id": dedicated.id,
            "revision": dedicated.revision,
            "dtype": "float16",
        }
    return config


def _experiment_summary(
    candidates: Sequence[_Candidate],
    windows: Sequence[Window],
    rows: dict[str, _Row],
    predictions: Sequence[dict[str, object]],
    reference: str,
) -> dict[str, object]:
    predictions_by_entry: dict[tuple[object, object], list[dict[str, object]]] = {}
    for item in predictions:
        predictions_by_entry.setdefault((item["entry"], item["seed"]), []).append(item)
    references = {
        candidate.entry.seed: candidate.entry
        for candidate in candidates
        if candidate.name == reference and not candidate.entry.experiments
    }
    omit = {"name", *EXPERIMENT_OPTIONS}
    pairs: dict[int, PredictionPair] = {}
    for candidate in candidates:
        entry = candidate.entry
        base = references.get(entry.seed)
        if (
            entry.experiments
            and base is not None
            and base.model_dump(exclude=omit) == entry.model_dump(exclude=omit)
        ):
            pairs[candidate.index] = PredictionPair(
                predictions_by_entry.get((reference, entry.seed), []),
                predictions_by_entry.get((candidate.name, entry.seed), []),
            )
    aggregate = compare_experiment(
        windows,
        {row_id: row.truth for row_id, row in rows.items()},
        _categories(candidates[0].ready.spec),
        pairs,
    )
    return dict(aggregate)


def _invalid(message: str) -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, message)


def _code(err: Exception) -> str:
    if isinstance(err, OpFailure):
        return err.errors[0].code
    return err.code.value if isinstance(err, SubledgerError) else ErrorCode.E_INTERNAL.value


def _candidates(request: ReplayRunRequest, project: Project) -> list[_Candidate]:
    """Read the file and check every entry, so that a bad one stops the replay before training.

    Entries of one name are the seeds of one candidate: only the seed may differ.
    """
    found: list[_Candidate] = []
    named: dict[str, str] = {}
    seeds: set[tuple[str, int]] = set()
    for index, entry in enumerate(read_entries(project, request.file, replay=True), start=1):
        name = entry.name or f"entry-{index}"
        ask = entry_request(entry, request.project, request.task, request.dataset)
        benchmark = is_embedding_benchmark(entry.rung, entry.params)
        dedicated = entry.category_rerank == RERANK_OPTION
        if dedicated and not benchmark:
            raise _invalid("The dedicated reranker needs the 4B embedding benchmark.")
        if benchmark and any(
            getattr(entry, key) is not None
            for key in REPLAY_ONLY
            if not (dedicated and key in ("category_rerank", "rerank_confidence"))
        ):
            raise _invalid("The embedding benchmark cannot use another replay option.")
        ready = prepare_run(ask, replay=True) if benchmark else prepare_run(ask)
        reranker = plan_dedicated_reranker(entry, ready) if dedicated else None
        settings = settings_hash(_entry_config(entry, ready.models[0], reranker))
        if named.setdefault(name, settings) != settings or (name, entry.seed) in seeds:
            raise _invalid("Entries that share a name must differ in their seed only.")
        seeds.add((name, entry.seed))
        options = [
            key
            for key in REPLAY_ONLY
            if key not in AGREEMENT_OPTIONS and getattr(entry, key) is not None
        ]
        if options:
            model = ready.models[0]
            if (
                ready.spec.shape != Shape.CLASSIFY
                or not ready.lookup_first
                or ready.blend_percent is not None
                or model.method != "embedding_head"
                or model.params.get("head", "logreg") != "logreg"
                or any(
                    ready.backends[step.backend].capabilities().data_leaves_machine
                    for step in ready.steps
                    if step == model or step.folder == PAYEE_LOOKUP
                )
            ):
                message = f"{options[0]} needs a local lookup-first logreg embedding head."
                raise _invalid(message)
            require_sklearn()
        if entry.category_intelligence is not None:
            if ready.models[0].base_model != "qwen3-embedding-0.6b":
                raise _invalid("Category evidence needs the frozen Qwen embedding head.")
            if not (entry.category_definitions or {}).keys() <= set(_categories(ready.spec)):
                raise _invalid("Category definitions must name configured labels.")
        companion = None
        if entry.companion is not None:
            ready, companion = with_companion(
                entry, ready, request.project, request.task, request.dataset
            )
        found.append(
            _Candidate(index, name, entry, ready, settings, companion=companion, dedicated=reranker)
        )
    return found


def _rows(project: Project, spec: TaskSpec, selection: Selection) -> dict[str, _Row]:
    """The train and dev rows of the selection, and no other row (REQ-016-04)."""
    time_field = str(spec.split.time_field)
    label_field = str(spec.shape_config["label_field"])
    group_field = str(spec.shape_config["payee_field"])
    found = selected_rows(project, selection)
    rows: dict[str, _Row] = {}
    for row_id in (*selection.train_ids, *selection.dev_ids):
        inputs: dict[str, JsonValue] = json.loads(found[row_id]["input_json"])
        labels: dict[str, JsonValue] = json.loads(found[row_id]["label_json"])
        rows[row_id] = _Row(
            inputs=inputs,
            day=str(inputs.get(time_field, "")),
            truth=str(labels[label_field]),
            key=payee_key(str(inputs.get(group_field, ""))),
        )
    return rows


def _clear(folder: Path) -> None:
    """Delete a folder. A file that stays would mix two windows, so the last failure is raised."""
    for wait_s in (1, 5, 15):  # Windows can hold a new file open for a moment
        shutil.rmtree(folder, ignore_errors=True)
        if not folder.exists():
            return
        time.sleep(wait_s)
    shutil.rmtree(folder)


def _release_model() -> None:
    gc.collect()
    if "torch" in sys.modules:
        sys.modules["torch"].cuda.empty_cache()


def _partition(selection: Selection, train: tuple[str, ...], tune: tuple[str, ...]) -> Selection:
    return replace(
        selection,
        train_ids=train,
        dev_ids=tune,
        dataset_hash=content_id("dh", {"train": list(train), "dev": list(tune)}),
    )


def _inner_fit[Fit](  # noqa: PLR0913, PLR0917 - one inner replay fit
    candidate: _Candidate,
    record: RunRecord,
    outer: Selection,
    rows: dict[str, _Row],
    steps: Sequence[Step],
    work: Path,
    artifacts: Path,
    fit: Callable[[InnerSplit], Fit],
) -> Fit | None:
    """Train on the inner split of outer train and fit there. None without enough history."""
    inner = inner_split(
        [(row_id, rows[row_id].day, rows[row_id].truth) for row_id in outer.train_ids]
    )
    if inner is None:
        return None
    return _train_inner(candidate.ready, record, outer, steps, work, artifacts, inner, fit)


def _train_inner[Fit](  # noqa: PLR0913, PLR0917 - one chronological fit
    ready: Prepared,
    record: RunRecord,
    outer: Selection,
    steps: Sequence[Step],
    work: Path,
    artifacts: Path,
    inner: InnerSplit,
    fit: Callable[[InnerSplit], Fit],
) -> Fit:
    part = _partition(outer, inner.train_ids, inner.tune_ids)
    sets = materialize(ready.project, part, work / "inner")
    # The inner lookup needs its own decision. There is no inner combined threshold to fit.
    train_steps(replace(ready, lookup_first=False), record, steps, sets, artifacts)
    found = fit(inner)
    _release_model()
    _clear(artifacts)
    return found


def _categories(spec: TaskSpec) -> tuple[str, ...]:
    return tuple(strings(spec.shape_config["labels"]) or ())


def _evidence(
    spec: TaskSpec, rows: dict[str, _Row], earlier: Sequence[str], queries: Sequence[str]
) -> ExampleIndex:
    """The labelled rows that the rerank may search. No query row is among them."""
    if not set(earlier).isdisjoint(queries):
        raise SubledgerError(ErrorCode.E_INTERNAL, "A rerank query is in its own evidence.")
    ordered = sorted(earlier)
    return ExampleIndex(
        [rows[row_id].inputs for row_id in ordered],
        [rows[row_id].truth for row_id in ordered],
        str(task_params(spec)["text_fields"]).split(","),
    )


def _experiment_window(
    candidate: _Candidate,
    rows: dict[str, _Row],
    earlier: Sequence[str],
    later: Sequence[str],
    artifacts: Path,
) -> ExperimentWindow:
    spec = candidate.ready.spec
    lexical = _evidence(spec, rows, earlier, later) if candidate.entry.rerank_history else None
    semantic = None
    if candidate.entry.category_intelligence:
        if not set(earlier).isdisjoint(later):
            raise SubledgerError(ErrorCode.E_INTERNAL, "A query is in its own category evidence.")
        ordered = sorted(earlier)
        semantic = CategoryEvidence(
            _categories(spec),
            candidate.entry.category_definitions or {},
            str(task_params(spec)["text_fields"]).split(","),
            [rows[row_id].inputs for row_id in ordered],
            [rows[row_id].truth for row_id in ordered],
        )
    return ExperimentWindow(artifacts, candidate.ready.models[0].folder, semantic, lexical)


def _fit_history(  # noqa: PLR0913, PLR0917 - one chronological stack
    candidate: _Candidate,
    record: RunRecord,
    outer: Selection,
    rows: dict[str, _Row],
    steps: Sequence[Step],
    work: Path,
    artifacts: Path,
) -> RerankFit:
    splits = rolling_splits(
        [(row_id, rows[row_id].day, rows[row_id].truth) for row_id in outer.train_ids]
    )
    if not splits:
        return RerankFit(None, "insufficient_history")

    def collect(inner: InnerSplit) -> list[RerankExample]:
        return _experiment_window(
            candidate, rows, inner.train_ids, inner.fit_ids, artifacts
        ).examples(
            [rows[row_id].inputs for row_id in inner.fit_ids],
            [rows[row_id].truth for row_id in inner.fit_ids],
        )

    # Adjacent outer windows share inner splits. A recipe may reuse their predictions
    # within this replay invocation. The weights are always fitted on this outer prefix.
    examples: list[RerankExample] = []
    for split in splits:
        if split not in candidate.history:
            candidate.history[split] = _train_inner(
                candidate.ready, record, outer, steps, work, artifacts, split, collect
            )
        examples.extend(candidate.history[split])
    return fit_rerank(examples)


def _dedicated_history(  # noqa: PLR0913, PLR0917 - one chronological history month
    candidate: _Candidate,
    record: RunRecord,
    outer: Selection,
    rows: dict[str, _Row],
    steps: Sequence[Step],
    work: Path,
    artifacts: Path,
    window: Window,
) -> list[EvidenceExample]:
    """Train before one history month and answer its test rows, out of sample."""
    reranker = candidate.dedicated
    assert reranker is not None  # noqa: S101 - the entry validator requires the reranker

    def answer(inner: InnerSplit) -> list[EvidenceExample]:
        signals: list[WindowPredictionEvidence] = []
        results, _, _ = predict_dedicated_window(
            artifacts / candidate.ready.models[0].folder, None,
            str(candidate.ready.spec.gate.max_accepted_error), reranker,
            [LabelledRow(i, rows[i].inputs, rows[i].truth) for i in inner.train_ids],
            [rows[i].inputs for i in inner.fit_ids],
            str(task_params(candidate.ready.spec)["text_fields"]).split(","),
            capture=signals.append,
        )  # fmt: skip
        truths = [rows[i].truth for i in inner.fit_ids]
        return evidence_examples(results, signals[0].test, truths)

    split = InnerSplit(window.train_ids, window.tune_ids, window.test_ids)
    return _train_inner(candidate.ready, record, outer, steps, work, artifacts, split, answer)


def _fitted_outputs(  # noqa: PLR0913, PLR0917 - one dedicated window with its fit
    candidate: _Candidate,
    window: Window,
    rows: dict[str, _Row],
    artifacts: Path,
    dev_path: Path,
    calibrate: Calibrate,
) -> tuple[list[RerankPrediction], float | None, list[dict[str, object]]]:
    """The dedicated window with fitted confidences. Its test month can be later history."""
    reranker, state = candidate.dedicated, candidate.fitted
    assert reranker is not None  # noqa: S101 - the entry validator requires the reranker
    assert state is not None  # noqa: S101 - `calibrate` comes from it
    signals: list[WindowPredictionEvidence] = []
    results, threshold, extras = predict_dedicated_window(
        artifacts / candidate.ready.models[0].folder, dev_path,
        str(candidate.ready.spec.gate.max_accepted_error), reranker,
        [LabelledRow(i, rows[i].inputs, rows[i].truth) for i in window.train_ids],
        [rows[i].inputs for i in window.test_ids],
        str(task_params(candidate.ready.spec)["text_fields"]).split(","),
        capture=signals.append, calibrate=calibrate,
    )  # fmt: skip
    truths = [rows[i].truth for i in window.test_ids]
    state.answered[window.month] = evidence_examples(results, signals[0].test, truths)
    return results, threshold, extras


def _ordinary_predictions(
    served: Path, inputs: Sequence[dict[str, JsonValue]]
) -> tuple[list[ConfidencePrediction], float | None]:
    predictor = load_predictor(served)
    threshold = load_decision(served).threshold
    outputs = predictor.predict(inputs)
    found: list[ConfidencePrediction] = []
    for output in outputs:
        confidence = output["confidence"]
        assert isinstance(confidence, float | int)  # noqa: S101 - the Predictor contract
        found.append(ConfidencePrediction(str(output["label"]), float(confidence), None))
    return found, threshold


def _experiment_predictions(  # noqa: PLR0913, PLR0917 - outer experiment prediction and tuning
    experiment: ExperimentWindow,
    dev_path: Path,
    limit: str,
    rank: RerankFit | None,
    inputs: Sequence[dict[str, JsonValue]],
    truths: Sequence[str],
) -> tuple[list[RerankPrediction], float | None, list[dict[str, object]]]:
    fit = rank or RerankFit(None, "not_requested")
    threshold = experiment.tune(dev_path, limit, fit)
    outputs = experiment.predict(inputs, fit)
    extras = [
        output.diagnostics(truth, fit, threshold)
        for output, truth in zip(outputs, truths, strict=True)
    ]
    return outputs, threshold, extras


def _window_outputs(  # noqa: PLR0913, PLR0917 - the trained parts of one window
    candidate: _Candidate,
    window: Window,
    rows: dict[str, _Row],
    artifacts: Path,
    dev_path: Path,
    fit: CorrectnessFit | None,
    rank: RerankFit | None,
    calibrate: Calibrate | None,
) -> tuple[
    Sequence[ConfidencePrediction | RerankPrediction | AgreementPrediction],
    float | None,
    list[dict[str, object]],
]:
    """Tune on the tune month and answer the test month."""
    ready = candidate.ready
    model = ready.models[0].folder
    truths = [rows[row_id].truth for row_id in window.test_ids]
    extras: list[dict[str, object]] = [{} for _ in window.test_ids]
    outputs: Sequence[ConfidencePrediction | RerankPrediction | AgreementPrediction]
    inputs = [rows[row_id].inputs for row_id in window.test_ids]
    limit = str(ready.spec.gate.max_accepted_error)
    if fit is not None:
        threshold = tune_threshold(artifacts, model, dev_path, limit, fit)
        found_confidence = predict_window(artifacts, model, inputs, fit)
        outputs = found_confidence
        extras = [
            output.diagnostics(truth, fit, threshold)
            for output, truth in zip(found_confidence, truths, strict=True)
        ]
    elif candidate.entry.experiments:
        experiment = _experiment_window(
            candidate, rows, window.train_ids, (*window.tune_ids, *window.test_ids), artifacts
        )
        outputs, threshold, extras = _experiment_predictions(
            experiment, dev_path, limit, rank, inputs, truths
        )
    elif calibrate is not None:
        outputs, threshold, extras = _fitted_outputs(
            candidate, window, rows, artifacts, dev_path, calibrate
        )
    elif candidate.dedicated is not None:
        capture = None
        if candidate.evidence is not None and window.month in candidate.evidence:
            capture = partial(candidate.evidence.__setitem__, window.month)
        outputs, threshold, extras = predict_dedicated_window(
            artifacts / model, dev_path, limit, candidate.dedicated,
            [LabelledRow(i, rows[i].inputs, rows[i].truth) for i in window.train_ids],
            inputs,
            str(task_params(ready.spec)["text_fields"]).split(","),
            capture=capture,
        )  # fmt: skip
    elif rank is not None:
        later = (*window.tune_ids, *window.test_ids)
        index = _evidence(ready.spec, rows, window.train_ids, later)
        threshold = tune_rerank_threshold(artifacts, model, dev_path, limit, rank, index)
        found_rank = predict_rerank_window(artifacts, model, inputs, rank, index)
        outputs = found_rank
        extras = [
            output.diagnostics(truth, rank, threshold)
            for output, truth in zip(found_rank, truths, strict=True)
        ]
    elif candidate.companion is not None:
        gated, threshold = predict_agreement_window(
            artifacts, model, inputs, dev_path, limit, lookup_first=ready.lookup_first
        )
        outputs = gated
        extras = [output.columns() for output in gated]
    else:
        outputs, threshold = _ordinary_predictions(artifacts / ready.served, inputs)
    return outputs, threshold, extras


def _run_window(  # noqa: PLR0913, PLR0917 - the parts of one window
    project: Project,
    record: RunRecord,
    selection: Selection,
    rows: dict[str, _Row],
    candidate: _Candidate,
    window: Window,
) -> list[dict[str, object]]:
    """Train on one window, predict its test month, then delete its files."""
    ready = candidate.ready
    work = record.run_dir / "replay" / "work" / f"e{candidate.index}-{window.month}"
    part = _partition(selection, window.train_ids, window.tune_ids)
    steps = [
        *(
            step
            for step in ready.steps[: -len(ready.models)]
            if ready.lookup_first and step.folder == PAYEE_LOOKUP
        ),
        *ready.models,
        *([candidate.companion] if candidate.companion else []),
    ]
    # The job runner collects into `artifacts/<method>` of the run, so one window at a time.
    artifacts = record.run_dir / "artifacts"
    for folder in (work, artifacts):  # what an interrupted replay left
        _clear(folder)
    try:
        fit: CorrectnessFit | None = None
        rank: RerankFit | None = None
        model = ready.models[0].folder
        if candidate.calibrates:

            def correctness(inner: InnerSplit) -> CorrectnessFit:
                return fit_window(
                    artifacts,
                    model,
                    [rows[row_id].inputs for row_id in inner.fit_ids],
                    [rows[row_id].truth for row_id in inner.fit_ids],
                )

            fit = _inner_fit(
                candidate, record, part, rows, steps, work, artifacts, correctness
            ) or CorrectnessFit(None, "insufficient_history")
        if candidate.reranks:

            def order(inner: InnerSplit) -> RerankFit:
                return fit_rerank_window(
                    artifacts,
                    model,
                    _evidence(ready.spec, rows, inner.train_ids, inner.fit_ids),
                    [rows[row_id].inputs for row_id in inner.fit_ids],
                    [rows[row_id].truth for row_id in inner.fit_ids],
                )

            rank = _inner_fit(
                candidate, record, part, rows, steps, work, artifacts, order
            ) or RerankFit(None, "insufficient_history")
        if candidate.entry.rerank_history:
            rank = _fit_history(candidate, record, part, rows, steps, work, artifacts)
        calibrate: Calibrate | None = None
        if candidate.fitted is not None:
            answer = partial(
                _dedicated_history, candidate, record, part, rows, steps, work, artifacts
            )
            calibrate = candidate.fitted.calibrator(window.month, answer)
        sets = materialize(project, part, work / "inputs")
        train_steps(ready, record, steps, sets, artifacts)
        outputs, threshold, extras = _window_outputs(
            candidate, window, rows, artifacts, sets.dev_path, fit, rank, calibrate
        )
        _release_model()
        if candidate.heads is not None:
            candidate.heads.keep(artifacts, candidate.head_folders, candidate.index, window.month)
    finally:
        for folder in (work, artifacts):
            shutil.rmtree(folder, ignore_errors=True)
    seen = {rows[row_id].key for row_id in window.train_ids} - {""}
    found: list[dict[str, object]] = []
    for row_id, output, extra in zip(window.test_ids, outputs, extras, strict=True):
        found.append(
            {
                "row_id": row_id,
                "entry": candidate.name,
                "month": window.month,
                "seed": candidate.entry.seed,
                "label": output.label,
                "confidence": repr(output.confidence),
                "filed": int(decide(output.confidence, threshold)),
                "is_repeat": int(rows[row_id].key in seen),
                **extra,
            }
        )
    return found


def _run_candidate(  # noqa: PLR0913, PLR0917 - the parts of one candidate
    project: Project,
    record: RunRecord,
    selection: Selection,
    rows: dict[str, _Row],
    candidate: _Candidate,
    windows: Sequence[Window],
) -> tuple[list[dict[str, object]], ReplayFailure | None]:
    """Every window of one entry. It stops at the first one that fails and keeps the earlier."""
    stored: list[dict[str, object]] = []
    columns = candidate.columns
    for window in windows:
        path = record.run_dir / "replay" / "windows" / f"e{candidate.index}-{window.month}.parquet"
        status = path.with_suffix(".status")
        try:
            if path.is_file():  # finished before a resume
                if candidate.fitted is not None:
                    candidate.fitted.restore(status, window.month)
                found = read_parquet(path, list(columns)).rows
            else:
                found = _run_window(project, record, selection, rows, candidate, window)
                if candidate.fitted is not None:
                    candidate.fitted.save(status, window.month)
                data = parquet_bytes(columns, found, required=columns == _COLUMNS)
                atomic_write_bytes(path, data)
            if candidate.fitted is not None:
                candidate.fitted.finish(window.month)
            stored.extend(found)
        except Exception as err:  # noqa: BLE001 - its text may hold row content
            failure = ReplayFailure(
                index=candidate.index,
                name=candidate.name,
                month=window.month,
                error_code=_code(err),
            )
            return stored, failure
    return stored, None


def _run_entries(  # noqa: PLR0913, PLR0917 - the inputs shared by all entries
    project: Project,
    record: RunRecord,
    selection: Selection,
    rows: dict[str, _Row],
    candidates: Sequence[_Candidate],
    windows: Sequence[Window],
) -> tuple[list[ReplayEntry], list[ReplayFailure], list[dict[str, object]]]:
    entries: list[ReplayEntry] = []
    failures: list[ReplayFailure] = []
    predictions: list[dict[str, object]] = []
    for candidate in candidates:
        stored, failure = _run_candidate(project, record, selection, rows, candidate, windows)
        predictions.extend(stored)
        if failure is not None:
            failures.append(failure)
        entries.append(
            ReplayEntry(
                index=candidate.index,
                name=candidate.name,
                rung=candidate.entry.rung,
                seed=candidate.entry.seed,
                settings_hash=candidate.settings,
                state="succeeded" if failure is None else "failed",
                error_code=None if failure is None else failure.error_code,
                windows=count_rows(_records(stored, rows)),
            )
        )
    return entries, failures, predictions


def _records(stored: Sequence[dict[str, object]], rows: dict[str, _Row]) -> list[RowRecord]:
    return [
        RowRecord(
            month=str(item["month"]),
            seed=int(str(item["seed"])),
            truth=rows[str(item["row_id"])].truth,
            label=str(item["label"]),
            confidence=float(str(item["confidence"])),
            filed=bool(item["filed"]),
            is_repeat=bool(item["is_repeat"]),
        )
        for item in stored
    ]


def _n_settings_tried(project: Project, task: str) -> int:
    found: set[str] = set()
    for record in RunStore(project).list(task):
        hashes = record.config.get("settings_hashes")
        if record.config.get("purpose") == _PURPOSE and isinstance(hashes, list):
            found.update(str(item) for item in hashes)
    return len(found)


def _pooled(
    candidates: Sequence[_Candidate], entries: Sequence[ReplayEntry]
) -> dict[str, list[WindowCounts]]:
    """The windows of each name, in file order. A month that a seed lacks is left out."""
    pooled: dict[str, list[WindowCounts]] = {}
    for name in dict.fromkeys(item.name for item in candidates):
        mine = [entry for entry in entries if entry.name == name]
        months = set[str].intersection(*({w.month for w in entry.windows} for entry in mine))
        pooled[name] = [w for entry in mine for w in entry.windows if w.month in months]
    return pooled


def _record(
    project: Project, task: str, config: dict[str, JsonValue], resume: str | None
) -> RunRecord:
    """The one run record of a replay: a new one, or the one that `--resume` names."""
    if resume is None:
        return RunStore(project).create(task, config, None)
    record = run_of_task(project, task, resume)
    if canonical_json(record.config) != canonical_json(config):
        raise _invalid("--resume needs a replay with the same settings, file and data.")
    return record


def _bind(
    project: Project, spec: TaskSpec, dataset_ids: Sequence[str]
) -> tuple[FrozenControls, str]:
    """The binding check, then the one tier that every summary of this replay names."""
    frozen = bound_controls(project, spec, dataset_ids)
    return frozen, isolation_tier(project, spec.name)


def run_replay(
    request: ReplayRunRequest, *, evidence: ReplayEvidenceCapture | None = None
) -> OpResult[BaseModel]:
    """`replay.run`: returns `ReplayReport`. A failed entry does not stop the next one."""
    _validate_evidence_request(request, evidence)
    project = open_project(request.project)
    spec = load_task(project, request.task)
    require_implemented(spec.shape)  # before the candidate file is read (REQ-004-04)
    frozen, tier = _bind(project, spec, request.dataset)
    if spec.split.method != "time" or spec.split.time_field is None:
        raise _invalid("A replay needs a task with a time split.")
    candidates = _candidates(request, project)
    names = [item.name for item in candidates]
    reference = request.reference or names[0]
    if reference not in names:
        raise _invalid("--reference is not the name of an entry of the file.")
    require_references([(item.name, item.entry) for item in candidates], reference)
    if request.keep_heads:
        require_linear_heads(
            [(item.ready, item.companion) for item in candidates],
        )
    with open_caller_file(request.file, project.root, store=project.protected().root) as handle:
        file_sha256 = sha256_bytes(handle.read())
    selection = select_rows(project, spec.name, request.dataset)
    rows = _rows(project, spec, selection)
    settings = WindowSettings(
        windows=request.windows, tune_months=request.tune_months, min_test=request.min_test
    )
    try:
        plan = build_windows([(i, row.day, row.truth) for i, row in rows.items()], settings)
    except ReplayError as err:
        raise _invalid(str(err)) from None
    capture = _capture_windows(evidence, request, candidates, plan.windows)

    config: dict[str, JsonValue] = {
        "task": spec.name,
        "task_version": spec.version,
        "task_spec_hash": spec_hash(spec),
        "purpose": _PURPOSE,
        "serving_rung": _PURPOSE,  # names no artifact folder
        "privacy_class": frozen.privacy_class,
        "dataset_ids": list(selection.dataset_ids),
        "dataset_hash": selection.dataset_hash,
        "settings": {
            **settings.model_dump(mode="json"),
            "confirm_months": request.confirm_months,
            "reference": reference,
        },
        "entries": [
            _entry_config(item.entry, item.ready.models[0], item.dedicated) for item in candidates
        ],
        "settings_hashes": [item.settings for item in candidates],
        "file_sha256": file_sha256,
    }
    record = _record(project, spec.name, config, request.resume)
    folder = record.run_dir / "replay"
    (folder / "windows").mkdir(parents=True, exist_ok=True)
    if any(candidate.entry.experiments for candidate in candidates):
        _clear_experiment_aggregates(folder)

    heads = HeadStore(folder / "heads") if request.keep_heads else None
    past: dict[str, Window] = {}
    if any(candidate.entry.rerank_confidence for candidate in candidates):
        past = history_windows([(i, row.day, row.truth) for i, row in rows.items()], settings)
    prepared = [
        replace(
            candidate,
            heads=heads,
            evidence=capture if evidence is not None and candidate.index == evidence.entry_index
            else None,
            fitted=EvidenceConfidence(past, settings.tune_months)
            if candidate.entry.rerank_confidence else None,
        )
        for candidate in candidates
    ]  # fmt: skip
    entries, failures, predictions = _run_entries(
        project, record, selection, rows, prepared, plan.windows
    )

    pooled = _pooled(candidates, entries)
    try:
        choice = choose(
            pooled,
            reference,
            Fraction(str(spec.gate.max_accepted_error)),
            request.confirm_months,
            planned=[window.month for window in plan.windows],
            wanted=request.windows,
        )
    except ReplayError as err:
        raise _invalid(str(err)) from None
    report = ReplayReport(
        run_id=record.run_id,
        task=spec.name,
        dataset_ids=list(selection.dataset_ids),
        dataset_hash=selection.dataset_hash,
        file_sha256=file_sha256,
        reference=reference,
        windows=request.windows,
        tune_months=request.tune_months,
        min_test=request.min_test,
        confirm_months=request.confirm_months,
        months=[window.month for window in plan.windows],
        passed_over=list(plan.passed_over),
        entries=entries,
        candidates=[
            ReplayCandidate(name=name, windows=pool_seeds(items), pooled=pooled_counts(items))
            for name, items in pooled.items()
        ],
        failures=failures,
        n_settings_tried=_n_settings_tried(project, spec.name),
        choice=choice,
    )
    _write_predictions(folder, candidates, predictions)
    _write_aggregates(
        folder,
        tier,
        frozen.scorer_hash,
        prepared,
        plan.windows,
        rows,
        predictions,
        reference,
        choice,
    )
    atomic_write_text(folder / "report.json", report.model_dump_json() + "\n")
    if evidence is not None:
        evidence.result = _complete_capture(
            report, capture, evidence.entry_index, candidates, plan.windows, predictions, rows,
            tier, frozen.scorer_hash,
        )  # fmt: skip
    warnings = [] if heads is None else heads.warnings()
    return OpResult[BaseModel](data=report, warnings=warnings, run_id=record.run_id)


def _validate_evidence_request(
    request: ReplayRunRequest, evidence: ReplayEvidenceCapture | None
) -> None:
    if evidence is not None:
        if "SUBLEDGER_AGENT" in os.environ:
            raise _invalid("Replay evidence is for local owner use.")
        if request.resume is not None or evidence.result is not None:
            raise _invalid("Replay evidence needs a fresh capture and replay.")


def _capture_windows(
    evidence: ReplayEvidenceCapture | None,
    request: ReplayRunRequest,
    candidates: Sequence[_Candidate],
    windows: Sequence[Window],
) -> dict[str, WindowPredictionEvidence | None]:
    if evidence is None:
        return {}
    if (
        not 1 <= evidence.entry_index <= len(candidates)
        or candidates[evidence.entry_index - 1].dedicated is None
    ):
        raise _invalid("Replay evidence needs the position of a dedicated reranker entry.")
    if any(
        item.entry.experiments
        or item.companion
        or item.calibrates
        or item.reranks
        or item.entry.rerank_confidence
        for item in candidates
    ):
        raise _invalid("Replay evidence does not support experiment or legacy replay sidecars.")
    if any(
        item.ready.backends[step.backend].capabilities().data_leaves_machine
        for item in candidates
        for step in item.ready.steps
    ):
        raise SubledgerError(ErrorCode.E_PRIVACY_REFUSED, "Replay evidence uses local backends.")
    selection = windows[: -request.confirm_months]
    if len(windows) != request.windows or not selection:
        raise _invalid("Replay evidence needs complete selection and confirmation windows.")
    return dict.fromkeys(window.month for window in selection)


def _public_groups(decided: Sequence[dict[str, object]], rows: dict[str, _Row]) -> list[Group]:
    groups: defaultdict[tuple[bool, bool, bool], set[int]] = defaultdict(set)
    for position, item in enumerate(decided):
        correct = item["label"] == rows[str(item["row_id"])].truth
        groups[bool(item["filed"]), correct, bool(item["is_repeat"])].add(position)
    return [frozenset(group) for group in groups.values()]


def _incomplete_capture(run_id: str) -> OpFailure:
    return OpFailure([_invalid("The replay evidence is incomplete.").to_item()], run_id=run_id)


def _complete_capture(  # noqa: PLR0913, PLR0917 - align the completed replay's selection windows
    report: ReplayReport,
    capture: dict[str, WindowPredictionEvidence | None],
    entry_index: int,
    candidates: Sequence[_Candidate],
    windows: Sequence[Window],
    predictions: Sequence[dict[str, object]],
    rows: dict[str, _Row],
    tier: str,
    scorer_hash: str,
) -> CapturedReplayEvidence:
    if report.failures:
        raise _incomplete_capture(report.run_id)
    found = {
        (item["entry"], item["seed"], item["row_id"]): item
        for item in predictions
        if str(item["month"]) in capture
    }
    selection: list[tuple[str, WindowPredictionEvidence]] = []
    diagnostics: list[tuple[list[DiagnosticRow], list[Group]]] = []
    for window in windows:
        if window.month not in capture:
            continue
        evidence = capture[window.month]
        if (
            evidence is None
            or len(evidence.test) != len(window.test_ids)
            or len(evidence.tune) != len(window.tune_ids)
        ):
            raise _incomplete_capture(report.run_id)
        selection.append((window.month, evidence))
        known: list[Group] = []
        tested: list[DiagnosticRow] = []
        for candidate in candidates:
            decided = [
                found.get((candidate.name, candidate.entry.seed, i)) for i in window.test_ids
            ]
            if any(item is None for item in decided):
                raise _incomplete_capture(report.run_id)
            complete = [item for item in decided if item is not None]
            known.extend(_public_groups(complete, rows))
            if candidate.index == entry_index:
                for item, signal in zip(complete, evidence.test, strict=True):
                    if item.get("route") != ("lookup" if signal is None else "model"):
                        raise _incomplete_capture(report.run_id)
                    correct = item["label"] == rows[str(item["row_id"])].truth
                    tested.append(DiagnosticRow(bool(item["filed"]), correct, signal))
        diagnostics.append((tested, known))
    diagnostic = diagnose_selection(diagnostics)
    return CapturedReplayEvidence(tuple(selection), diagnostic, scorer_hash, tier)


def _write_aggregates(  # noqa: PLR0913, PLR0917 - the parts of one replay
    folder: Path,
    tier: str,
    scorer_hash: str,
    candidates: Sequence[_Candidate],
    windows: Sequence[Window],
    rows: dict[str, _Row],
    predictions: Sequence[dict[str, object]],
    reference: str,
    choice: Choice,
) -> None:
    """The local summaries of the replay-only options, each under the bound task."""
    record = {"isolation_tier": tier, "scorer_code_hash": scorer_hash}
    statuses = [
        {"entry": item.name, "seed": item.entry.seed, "month": month, "status": status}
        for item in candidates
        if item.fitted is not None
        for month, status in item.fitted.finished.items()
    ]
    if any(candidate.fitted is not None for candidate in candidates):
        content = record | {"windows": statuses}
        atomic_write_text(folder / "rerank_confidence.json", json.dumps(content, indent=2) + "\n")
    if any(candidate.entry.experiments for candidate in candidates):
        experiment = record | _experiment_summary(candidates, windows, rows, predictions, reference)
        atomic_write_text(folder / "experiment.json", json.dumps(experiment, indent=2) + "\n")
    if any(candidate.companion for candidate in candidates):
        entries = agreement_summary(
            [(item.name, item.entry) for item in candidates if item.companion],
            predictions,
            {row_id: row.truth for row_id, row in rows.items()},
            Fraction(str(candidates[0].ready.spec.gate.max_accepted_error)),
            reference,
            choice,
        )
        agreement = record | {"entries": entries}
        atomic_write_text(folder / "agreement.json", json.dumps(agreement, indent=2) + "\n")


def _write_predictions(
    folder: Path, candidates: Sequence[_Candidate], predictions: Sequence[dict[str, object]]
) -> None:
    columns = dict(_COLUMNS)
    for candidate in candidates:
        columns |= candidate.columns
    atomic_write_bytes(
        folder / "predictions.parquet",
        parquet_bytes(columns, predictions, required=columns == _COLUMNS),
    )
    legacy = [candidate for candidate in candidates if not candidate.entry.experiments]
    legacy_keys = {(candidate.name, candidate.entry.seed) for candidate in legacy}
    legacy_rows = [row for row in predictions if (row["entry"], row["seed"]) in legacy_keys]
    has_experiment = len(legacy) != len(candidates)
    if any(candidate.calibrates for candidate in legacy):
        counts = confidence_counts(legacy_rows)
        atomic_write_text(folder / "confidence.json", json.dumps(counts, indent=2) + "\n")
    elif has_experiment:
        (folder / "confidence.json").unlink(missing_ok=True)
    if any(candidate.reranks for candidate in legacy):
        reranks = rerank_counts(legacy_rows)
        atomic_write_text(folder / "rerank.json", json.dumps(reranks, indent=2) + "\n")
    elif has_experiment:
        (folder / "rerank.json").unlink(missing_ok=True)


def _clear_experiment_aggregates(folder: Path) -> None:
    """Discard previous aggregate exports before recomputing the experiment."""
    for name in ("confidence.json", "rerank.json", "experiment.json"):
        (folder / name).unlink(missing_ok=True)


def show_replay(request: ReplayShowRequest) -> OpResult[BaseModel]:
    """`replay.show`: the stored report of a replay run."""
    project = open_project(request.project)
    record = RunStore(project).get(request.run)
    bound_controls(project, load_task(project, record.task))
    if record.config.get("purpose") != _PURPOSE:
        raise _invalid("The run is not a replay.")
    path = record.run_dir / "replay" / "report.json"
    if not path.is_file():
        message = "This replay has no report yet. Finish it with replay run --resume."
        raise SubledgerError(ErrorCode.E_JOB_NOT_FINISHED, message)
    return OpResult[BaseModel](
        data=ReplayReport.model_validate_json(path.read_bytes()), run_id=record.run_id
    )
