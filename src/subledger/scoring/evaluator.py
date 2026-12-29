"""`eval.run`: the only module that reads the locked holdout (SPEC-007 section 1.1).

Order: run and lock checks, privacy binding, frozen spec hash, artifacts, chain checks, quota
charge, holdout read, score, files. Nothing is released before the charge. A Classify and a Match
run differ only in their artifacts' `output_kind`, their comparators and how the rows are scored.

A used-up quota is refused before the chain checks. One of them can need one value from the
holdout rows before the charge (SPEC-007 section 1.2b): `_has_real_row` returns only that flag.
"""

import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict, JsonValue

from subledger.backends.base import ArtifactManifest, verify_manifest
from subledger.backends.links import accept_links
from subledger.backends.registry import load_predictor
from subledger.backends.threshold import load_decision
from subledger.core.errors import DEFAULT_HINTS, ErrorCode, ErrorItem, SubledgerError
from subledger.core.operation import OpResult
from subledger.core.types import utc_now_iso
from subledger.data.split import EVALUATION_KIND
from subledger.scoring import tier
from subledger.scoring.chain_checks import (
    check_artifacts,
    earliest_day,
    one_refusal,
    verified_digest,
)
from subledger.scoring.gate import replay_gate
from subledger.scoring.match_metrics import (
    MatchRung,
    count_distinct_unit_values,
    count_records,
    count_true_link_units,
    match_increment,
    score_match_rung,
)
from subledger.scoring.match_rows import CaseRow, build_match_cases, predict_links
from subledger.scoring.metrics import (
    Scored,
    bootstrap_seed,
    count_unscored_classes,
    increment,
    score_rung,
    with_macro_intervals,
)
from subledger.scoring.models import (
    CANDIDATE,
    COMPARATORS,
    MATCH_COMPARATORS,
    MATCH_RULE,
    SCORER_VERSION,
    GateInputs,
    Increment,
    Report,
    RungRow,
    ScoringFailure,
)
from subledger.scoring.quota import (
    Charge,
    Recorded,
    charge_quota,
    record_report_id,
    recorded_evaluation,
    refuse_used_up,
)
from subledger.scoring.receipt import artifact_dir, record_receipt
from subledger.scoring.report import (
    load_report,
    report_id_for,
    report_warnings,
    scorer_hash,
    write_report,
)
from subledger.shapes.classify import payee_key
from subledger.shapes.enums import Shape
from subledger.storage.runs import RunRecord, RunStore
from subledger.taskspec.loader import load_task_file, spec_hash
from subledger.taskspec.models import GateSpec, TaskSpec

if TYPE_CHECKING:
    from subledger.backends.base import Predictor, UpstreamRun
    from subledger.storage.project import Project
    from subledger.storage.protected import ProtectedStore
    from subledger.storage.records import FrozenControls, HoldoutRow, HoldoutState

__all__ = [
    "Evidence",
    "EvidenceRow",
    "Ready",
    "check_promotable_chain",
    "classify_shape",
    "eval_run",
    "holdout_evidence",
    "payee_unit",
    "ready_run",
    "train_payee_keys",
]


class _RunConfig(BaseModel):
    """The keys of `config.json` that the scorer reads (SPEC-013 section 1.4)."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    task_version: int
    task_spec_hash: str
    dataset_ids: list[str]
    dataset_hash: str
    backend: str
    recipe_id: str
    serving_rung: str = CANDIDATE  # the report candidate (REQ-007-42)


class _Shape(BaseModel):
    """The `shape_config` keys of a Classify task; the loader has validated them."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    label_field: str
    labels: list[str]
    payee_field: str


class _MatchShape(BaseModel):
    """The `shape_config` keys of a Match task that the scorer reads."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    unit_fields: list[str]


@dataclass(frozen=True, slots=True)
class Ready:
    """A run that may be scored: the lock, the binding and the frozen spec were checked."""

    record: RunRecord
    config: _RunConfig
    spec: TaskSpec
    shape: _Shape | _MatchShape
    frozen: "FrozenControls"
    state: "HoldoutState"
    charge: Charge

    @property
    def gate(self) -> GateSpec:
        return GateSpec.model_validate(self.frozen.gate)


@dataclass(frozen=True, slots=True)
class EvidenceRow:
    row_id: str
    truth: str
    unit: str


@dataclass(frozen=True, slots=True)
class Evidence:
    """The rows of one split with a run's answers. It never leaves `subledger.scoring`."""

    run_id: str
    task: str
    split: Literal["dev", "holdout"]
    kind: Literal["dev", "smoke", "real"]
    rows: list[EvidenceRow]
    scored: Scored  # the serving rung, in row order
    labels: list[str]
    train_keys: frozenset[str]
    seed: int
    min_units: int


@dataclass(frozen=True, slots=True)
class _Rung:
    name: str
    predictor: "Predictor"
    threshold: float | None
    manifest: ArtifactManifest


@dataclass(frozen=True, slots=True)
class _Inputs:
    """Everything resolved before the holdout is read."""

    record: RunRecord
    config: _RunConfig
    shape: _Shape | _MatchShape
    frozen: "FrozenControls"
    state: "HoldoutState"
    charge: Charge
    rungs: list[_Rung]  # the comparators, then the serving rung unless it is one of them
    served_sha256: str  # of the verified manifest bytes of the serving rung
    tier: Literal["T0", "T1", "T2"]
    train_keys: frozenset[str]  # empty for a Match task


@dataclass(frozen=True, slots=True)
class _Scores:
    """The parts of a report that depend on the task's shape."""

    table: list[RungRow]  # one row for each rung
    comparators: tuple[str, ...]
    n_holdout: int
    n_units: int
    increment: Increment
    fields: dict[str, object]  # the other report fields of the shape
    per_row: list[dict[str, JsonValue]]


def _task_spec(project: "Project", task: str) -> TaskSpec:
    path = project.paths().task_dir(task) / "task.yaml"
    if not path.is_file():
        raise SubledgerError(ErrorCode.E_TASK_NOT_FOUND, "The task does not exist.")
    return load_task_file(path)


def _verify_rungs(
    run_dir: Path, names: tuple[str, ...], output_kind: Literal["label", "links"]
) -> list[tuple[str, Path, ArtifactManifest]]:
    """Verify each rung's manifest, with its members, and its `output_kind`.

    This runs before the quota charge, so an artifact that does not fit the task's shape costs
    nothing (REQ-007-49). It loads no predictor.
    """
    found: list[tuple[str, Path, ArtifactManifest]] = []
    for name in dict.fromkeys(names):
        directory = artifact_dir(run_dir, name)
        manifest = verify_manifest(directory)
        if manifest.output_kind != output_kind:
            raise SubledgerError(
                ErrorCode.E_VALIDATION,
                f"The artifact of {name} returns {manifest.output_kind}; "
                f"this task needs {output_kind}.",
            )
        found.append((name, directory, manifest))
    return found


def _load_rungs(
    verified: list[tuple[str, Path, ArtifactManifest]], load: "Callable[[Path], Predictor] | None"
) -> list[_Rung]:
    """Read each rung's frozen threshold and predictor. Call it after `_check_chain`.

    The loader gets the manifest that was checked and refuses any other. `load` stands in for it.
    """
    rungs: list[_Rung] = []
    for name, directory, manifest in verified:
        threshold = load_decision(directory).threshold
        predictor = load_predictor(directory, manifest) if load is None else load(directory)
        rungs.append(_Rung(name, predictor, threshold, manifest))
    return rungs


def _has_real_row(store: "ProtectedStore", task: str, state: "HoldoutState") -> bool:
    """One real row is enough (REQ-007-52). Read before the charge; only this flag leaves."""
    if state.evidence == "real":  # no row is synthetic: nothing to read
        return True
    return any(row.provenance == "real" for row in store.holdout_read(task))


def _check_chain(
    project: "Project",
    spec: TaskSpec,
    state: "HoldoutState",
    verified: list[tuple[str, Path, ArtifactManifest]],
    dataset_hash: str,
) -> "list[UpstreamRun]":
    """Check what the run is to be scored with, against the split that the carve froze."""
    frozen = state.frozen
    if frozen is None:
        raise SubledgerError(ErrorCode.E_HOLDOUT_NOT_LOCKED, "The holdout is not locked.")
    store = project.protected()
    return check_artifacts(
        project,
        [(directory, manifest) for _, directory, manifest in verified],
        dataset_hash=dataset_hash,
        has_real_row=lambda: _has_real_row(store, spec.name, state),
        earliest_day=lambda: earliest_day(spec, frozen),
    )


def check_promotable_chain(
    project: "Project", task: str, run_id: str, serving: str
) -> "list[UpstreamRun]":
    """Repeat the chain checks for promotion, and return the upstream runs of the chain."""
    record = RunStore(project).get(run_id)
    state = project.protected().holdout_state(task)
    spec = _task_spec(project, task)
    match = spec.shape is Shape.MATCH
    comparators = MATCH_COMPARATORS if match else COMPARATORS
    verified = _verify_rungs(record.run_dir, (*comparators, serving), "links" if match else "label")
    dataset_hash = _RunConfig.model_validate(record.config).dataset_hash
    return _check_chain(project, spec, state, verified, dataset_hash)


def train_payee_keys(run_dir: Path, payee_field: str) -> frozenset[str]:
    """Return the payee keys seen in train, to split the increment into repeat and new."""
    import duckdb  # noqa: PLC0415 - heavy, loaded only when needed

    path = run_dir / "inputs" / "train.parquet"
    if not path.is_file():
        raise SubledgerError(ErrorCode.E_VALIDATION, "The run has no train file.")
    with duckdb.connect() as db:
        rows = db.execute(
            "SELECT input_json FROM read_parquet(?) ORDER BY row_id", [str(path)]
        ).fetchall()
    keys = (_key(json.loads(str(value)), payee_field) for (value,) in rows)
    return frozenset(key for key in keys if key)


def _key(values: Mapping[str, JsonValue], payee_field: str) -> str:
    text = values.get(payee_field)
    return payee_key(text) if isinstance(text, str) else ""


def payee_unit(row_id: str, values: Mapping[str, JsonValue], payee_field: str) -> str:
    """The payee key of a row. An empty key is its own unit; keys hold no ":", so they differ."""
    return _key(values, payee_field) or f"row:{row_id}"


def _predict(
    rung: _Rung, inputs: list[dict[str, JsonValue]]
) -> tuple[list[str | None], list[float | None]]:
    """Project each output onto its label and confidence. A missing value stays `None`."""
    outputs = rung.predictor.predict(inputs)
    if len(outputs) != len(inputs):
        raise SubledgerError(ErrorCode.E_INTERNAL, "A predictor returned the wrong row count.")
    labels: list[str | None] = []
    confidences: list[float | None] = []
    for output in outputs:
        label, confidence = output.get("label"), output.get("confidence")
        labels.append(label if isinstance(label, str) else None)
        if isinstance(confidence, bool) or not isinstance(confidence, int | float):
            confidences.append(None)
        else:
            confidences.append(float(confidence))
    return labels, confidences


def _score_classify(
    inputs: _Inputs, shape: _Shape, rows: "list[HoldoutRow]", min_units: int, seed: int
) -> _Scores:
    truths = [str(row.label.get(shape.label_field)) for row in rows]
    keys = [_key(row.input, shape.payee_field) for row in rows]
    units = [payee_unit(row.row_id, row.input, shape.payee_field) for row in rows]
    repeat = [key in inputs.train_keys for key in keys]
    n_units = len(set(units))

    scored: dict[str, Scored] = {}
    for rung in inputs.rungs:
        labels, confidences = _predict(rung, [row.input for row in rows])
        scored[rung.name] = Scored.at_threshold(rung.name, labels, confidences, rung.threshold)
    names = [rung.name for rung in inputs.rungs]
    serving = inputs.config.serving_rung
    table = [score_rung(truths, scored[name], shape.labels) for name in names]
    if n_units >= min_units:
        predictions = [scored[name].predicted for name in names]
        table = with_macro_intervals(table, truths, predictions, shape.labels, units, seed)
    return _Scores(
        table=table,
        comparators=COMPARATORS,
        n_holdout=len(rows),
        n_units=n_units,
        increment=increment(
            truths,
            scored[serving],
            scored["payee_lookup"],
            units,
            repeat,
            seed=seed,
            min_units=min_units,
        ),
        fields={
            "sampling_unit": "payee_key",
            "n_unscored_classes": count_unscored_classes(truths, shape.labels),
        },
        per_row=[
            {
                "row_id": row.row_id,
                "rung": name,
                "label": scored[name].predicted[i],
                "accepted": scored[name].accepted[i],
            }
            for name in names
            for i, row in enumerate(rows)
        ],
    )


def _score_match(
    inputs: _Inputs, shape: _MatchShape, rows: "list[HoldoutRow]", min_units: int, seed: int
) -> _Scores:
    built = build_match_cases(
        [CaseRow(row.row_id, row.input, row.label) for row in rows], shape.unit_fields
    )
    cases = built.cases
    rungs = {
        rung.name: MatchRung(rung.name, rung.threshold, predict_links(rung.predictor, built))
        for rung in inputs.rungs
    }
    per_row: list[dict[str, JsonValue]] = []
    for name, rung in rungs.items():
        for row, output in zip(rows, rung.outputs, strict=True):
            decision = accept_links(output, rung.threshold)
            per_row.append(
                {
                    "row_id": row.row_id,
                    "rung": name,
                    "accepted": [list(link) for link in decision.accepted],
                    "review": [list(link) for link in decision.review],
                }
            )
    return _Scores(
        table=[score_match_rung(cases, rung) for rung in rungs.values()],
        comparators=MATCH_COMPARATORS,
        n_holdout=count_records(cases),
        n_units=count_true_link_units(cases),
        increment=match_increment(
            cases,
            rungs[inputs.config.serving_rung],
            rungs[MATCH_RULE],
            seed=seed,
            min_units=min_units,
        ),
        fields={
            "sampling_unit": "match_unit",
            "n_unscored_classes": 0,
            "n_cases": len(cases),
            "n_distinct_unit_values": count_distinct_unit_values(cases, built.unit_values),
        },
        per_row=per_row,
    )


def _score(
    inputs: _Inputs, rows: "list[HoldoutRow]", generated_at: str, n_prior: int
) -> tuple[Report, list[dict[str, JsonValue]]]:
    """Return the report and the per-row predictions, which stay in the protected store."""
    shape, frozen = inputs.shape, inputs.frozen
    gate = GateSpec.model_validate(frozen.gate)
    seed = bootstrap_seed(inputs.charge.holdout_hash)
    if isinstance(shape, _MatchShape):
        scores = _score_match(inputs, shape, rows, gate.min_units, seed)
    else:
        scores = _score_classify(inputs, shape, rows, gate.min_units, seed)
    serving = inputs.config.serving_rung
    by_rung = {row.rung: row for row in scores.table}
    candidate = by_rung[serving]
    baselines = [by_rung[name] for name in scores.comparators]

    gate_inputs = GateInputs(
        primary=str(frozen.metric["primary"]),
        floors=gate.floors,
        baseline_margin=gate.baseline_margin,
        coverage=gate.coverage,
        max_accepted_error=gate.max_accepted_error,
        min_holdout_rows=gate.min_holdout_rows,
        min_units=gate.min_units,
        candidate=serving,
        comparators=list(scores.comparators),
    )
    verdict = replay_gate(gate_inputs, candidate, baselines, scores.n_holdout, scores.n_units)
    smoke = any(row.provenance == "synthetic" for row in rows)
    # `first_record` is for the chain check alone: no result returns it (SPEC-006 section 1.4).
    split = {key: value for key, value in frozen.split.items() if key != "first_record"}
    for method, kind in EVALUATION_KIND.items():
        if split.get("method") == method:
            split["evaluation_kind"] = kind
    served = next(rung for rung in inputs.rungs if rung.name == serving)
    report = Report.model_validate(
        {
            "report_id": "",
            "run_id": inputs.charge.run_id,
            "generated_at": generated_at,
            "task": inputs.charge.task,
            "scorer_version": SCORER_VERSION,
            "tier": inputs.tier,
            "scorer_hash": inputs.charge.scorer_hash,
            "evidence": "smoke" if smoke else "real",
            "evidence_note": "synthetic holdout; smoke test only" if smoke else "real holdout",
            "split": split,
            "n_holdout": scores.n_holdout,
            "holdout_hash": inputs.charge.holdout_hash,
            "n_units": scores.n_units,
            **scores.fields,
            "n_prior_evaluations": n_prior,
            "candidate": candidate,
            "baselines": baselines,
            "increment": scores.increment,
            "gate_inputs": gate_inputs,
            "gate": verdict,
            "promotable": verdict.passed and not smoke,
            "teacher_margin": None,
            "lineage": {
                "task": inputs.charge.task,
                "task_version": inputs.config.task_version,
                "task_spec_hash": inputs.config.task_spec_hash,
                "dataset_hash": inputs.config.dataset_hash,
                "recipe_id": inputs.config.recipe_id,
                "backend": inputs.config.backend,
                "method": served.manifest.method,
                "artifact_manifest_sha256": inputs.served_sha256,
                **served.manifest.model_dump(
                    include={"library_versions", "gpu_name", "driver_version", "seeds"}
                ),
            },
        }
    )
    report = report.model_copy(update={"report_id": report_id_for(report)})
    return report, scores.per_row


def _stored(project: "Project", charge: Charge, recorded: Recorded) -> Report | None:
    """Return the stored report only if it is still the one that was charged.

    `n_prior_evaluations` is outside the report id, so it is compared with the quota rows.
    """
    try:
        report = load_report(project, charge.run_id)
    except SubledgerError:
        return None
    same = report.report_id == recorded.report_id == report_id_for(report)
    counted = report.n_prior_evaluations == recorded.n_prior
    return report if same and counted and report.run_id == charge.run_id else None


def _outcome(report: Report) -> OpResult[Report]:
    warnings = report_warnings(report)
    if report.gate.passed:
        return OpResult[Report](data=report, warnings=warnings, run_id=report.run_id)
    codes = ", ".join(sorted({reason.code for reason in report.gate.reasons}))
    error = ErrorItem(
        code=ErrorCode.E_GATE_FAILED,
        message=f"The gate failed: {codes}.",
        hint=DEFAULT_HINTS[ErrorCode.E_GATE_FAILED],
    )
    raise ScoringFailure([error], data=report, run_id=report.run_id, warnings=warnings)


def ready_run(project: "Project", task: str, run_id: str) -> Ready:
    """Check everything that needs no holdout row and no artifact. It charges nothing."""
    record = RunStore(project).get(run_id)
    store = project.protected()
    state = store.holdout_state(task)
    frozen, holdout_hash = state.frozen, state.holdout_hash
    if not state.locked or frozen is None or holdout_hash is None:
        raise SubledgerError(ErrorCode.E_HOLDOUT_NOT_LOCKED, "The holdout is not locked.")
    if record.task != task:
        raise SubledgerError(ErrorCode.E_VALIDATION, "The run belongs to another task.")
    spec = _task_spec(project, task)
    config = _RunConfig.model_validate(record.config)
    for dataset_id in config.dataset_ids:
        store.check_binding(
            task, privacy_class=spec.privacy.privacy_class.value, dataset_id=dataset_id
        )
    if spec_hash(spec) != frozen.spec_hash:
        raise SubledgerError(ErrorCode.E_GATE_FAILED, "gate changed since lock")
    if config.task_spec_hash != frozen.spec_hash:
        raise SubledgerError(ErrorCode.E_GATE_FAILED, "run trained under another spec")
    charge = Charge(task, run_id, frozen.spec_hash, holdout_hash, scorer_hash())
    shape_model = _MatchShape if spec.shape is Shape.MATCH else _Shape
    shape = shape_model.model_validate(spec.shape_config)
    return Ready(record, config, spec, shape, frozen, state, charge)


def classify_shape(ready: Ready) -> _Shape:
    """The Classify shape of a run.

    `eval.compare` scores one label for each row, so it refuses a Match run (REQ-007-47). Call it
    before any charge and any holdout read.
    """
    if not isinstance(ready.shape, _Shape):
        raise SubledgerError(
            ErrorCode.E_SHAPE_NOT_IMPLEMENTED,
            "`eval compare` works for a Classify task only.",
            "Read the report of `eval run` for a Match run.",
        )
    return ready.shape


@dataclass(frozen=True, slots=True)
class _Checked:
    """A run that passed every check that comes before the charge."""

    verified: list[tuple[str, Path, ArtifactManifest]]
    served_sha256: str  # of the verified manifest bytes of the serving rung
    upstreams: "list[UpstreamRun]"


def _check_before_charge(project: "Project", ready: Ready) -> _Checked:
    """Every check of a run that comes before the charge, for `eval_run` and `holdout_evidence`.

    The artifacts fit the task's shape (REQ-007-49), the quota is not used up and the chain checks
    of section 1.2b pass. It loads no predictor and charges nothing. What a caller does between
    this and the charge goes inside `one_refusal(upstreams)`.
    """
    match = isinstance(ready.shape, _MatchShape)
    comparators = MATCH_COMPARATORS if match else COMPARATORS
    verified = _verify_rungs(
        ready.record.run_dir,
        (*comparators, ready.config.serving_rung),
        "links" if match else "label",
    )
    served_sha256 = verified_digest(verified, ready.config.serving_rung)
    refuse_used_up(project.protected(), ready.charge)  # no check below may read a row for free
    upstreams = _check_chain(project, ready.spec, ready.state, verified, ready.config.dataset_hash)
    return _Checked(verified, served_sha256, upstreams)


def _stored_scores(store: "ProtectedStore", ready: Ready, rows: "list[HoldoutRow]") -> Scored:
    """The serving rung's answers as `eval_run` stored them, in the order of `rows`."""
    rung = ready.config.serving_rung
    stored = {
        str(item["row_id"]): item
        for item in store.holdout_read_predictions(ready.charge.task, ready.charge.run_id)
        if item["rung"] == rung
    }
    if stored.keys() != {row.row_id for row in rows}:
        raise SubledgerError(ErrorCode.E_VALIDATION, "The stored predictions are not complete.")
    answers = [stored[row.row_id] for row in rows]
    labels = [None if answer["label"] is None else str(answer["label"]) for answer in answers]
    return Scored(rung, None, labels, [answer["accepted"] is True for answer in answers])


def holdout_evidence(
    project: "Project", ready: Ready, *, clock: Callable[[], datetime] | None = None
) -> Evidence:
    """Charge one evaluation, then read the holdout and the answers that `eval_run` stored."""
    shape = classify_shape(ready)
    store, charge = project.protected(), ready.charge
    recorded = recorded_evaluation(store, charge)
    if recorded is None or _stored(project, charge, recorded) is None:
        raise SubledgerError(
            ErrorCode.E_VALIDATION,
            "The run has no report from this scorer.",
            "Run `eval run` for it first.",
        )
    checked = _check_before_charge(project, ready)
    with one_refusal(checked.upstreams):
        train_keys = train_payee_keys(ready.record.run_dir, shape.payee_field)
    charge_quota(store, charge, utc_now_iso(clock or (lambda: datetime.now(UTC))))
    try:
        rows = sorted(store.holdout_read(charge.task), key=lambda row: row.row_id)
        return Evidence(
            run_id=charge.run_id,
            task=charge.task,
            split="holdout",
            kind="smoke" if any(row.provenance == "synthetic" for row in rows) else "real",
            rows=[
                EvidenceRow(
                    row.row_id,
                    str(row.label.get(shape.label_field)),
                    payee_unit(row.row_id, row.input, shape.payee_field),
                )
                for row in rows
            ],
            scored=_stored_scores(store, ready, rows),
            labels=shape.labels,
            train_keys=train_keys,
            seed=bootstrap_seed(charge.holdout_hash),
            min_units=ready.gate.min_units,
        )
    except SubledgerError:
        raise
    except Exception:  # noqa: BLE001 - as in `eval_run`: no row text may leave
        raise SubledgerError(
            ErrorCode.E_INTERNAL, "Scoring failed after the holdout was read."
        ) from None


def eval_run(
    project: "Project",
    task: str,
    run_id: str,
    *,
    clock: Callable[[], datetime] | None = None,
    load: "Callable[[Path], Predictor] | None" = None,
) -> OpResult[Report]:
    """Score a run on the holdout and write `metrics.json`, `report.json` and `report.md`.

    A passed gate returns the report, with its warnings. A failed gate raises `ScoringFailure`
    with `E_GATE_FAILED`, the report as `data` and the same warnings. Other refusals raise
    `SubledgerError`.
    """
    ready = ready_run(project, task, run_id)
    record, config, shape, charge = ready.record, ready.config, ready.shape, ready.charge
    store = project.protected()
    recorded = recorded_evaluation(store, charge)
    if recorded is not None:
        stored = _stored(project, charge, recorded)
        if stored is not None:
            return _outcome(stored)

    checked = _check_before_charge(project, ready)
    # A load fault must not differ from a failed upstream check.
    with one_refusal(checked.upstreams):
        rungs = _load_rungs(checked.verified, load)
        train_keys = (
            train_payee_keys(record.run_dir, shape.payee_field)
            if isinstance(shape, _Shape)
            else frozenset[str]()
        )
    inputs = _Inputs(
        record=record,
        config=config,
        shape=shape,
        frozen=ready.frozen,
        state=ready.state,
        charge=charge,
        rungs=rungs,
        served_sha256=checked.served_sha256,
        tier=tier.stamp(
            tier.host_facts(),
            agent_user=store.agent_user(),
            store_root=store.root,
            carve_state=ready.state.carve_state,
        ),
        train_keys=train_keys,
    )
    now = utc_now_iso(clock or (lambda: datetime.now(UTC)))
    charged = charge_quota(store, charge, now)
    try:
        rows = sorted(store.holdout_read(task), key=lambda row: row.row_id)
        report, per_row = _score(inputs, rows, now, charged.n_prior)
    except SubledgerError:
        raise  # a typed error has a message with no row text
    except Exception:  # noqa: BLE001 - an error after the read must not carry row text out
        # from None: a chained cause can hold holdout row text (REQ-001-28).
        raise SubledgerError(
            ErrorCode.E_INTERNAL, "Scoring failed after the holdout was read."
        ) from None
    record_report_id(store, charged.seq, report.report_id)
    store.holdout_write_predictions(task, run_id, per_row)
    record_receipt(project, report, write_report(record.run_dir, report))
    return _outcome(report)
