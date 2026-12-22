"""The `local-cpu` backend: trains in the calling process (SPEC-009 1.4, ADR-015).

Params (all strings unless noted): `text_fields` (comma-separated), `label_field`, `labels_json`,
`payee_field`, `max_accepted_error`; for `tfidf_logreg` also the ints `n_features_log2`,
`ngram_max`, `c_milli` and `max_iter`.

Call order: `submit` (trains, terminal on return), `status`, then `fetch_artifacts` on the same
backend instance. A failed job reports `failed` with the exception class as `message`.
"""

import shutil
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Final

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from subledger.backends.base import (
    DECISION_FILE,
    MANIFEST_FILE,
    MAX_PARAMS,
    ArtifactFile,
    ArtifactManifest,
    Capabilities,
    CostEstimate,
    JobHandle,
    JobSpec,
    JobStatus,
    LogChunk,
    job_spec_id,
)
from subledger.backends.local_cpu.baselines import (
    TrainRow,
    build_keyword_rules,
    build_majority,
    build_payee_lookup,
)
from subledger.backends.local_cpu.predictor import MODEL_FILES, load_model
from subledger.backends.local_cpu.train import TfidfParams, fit_tfidf, require_sklearn
from subledger.backends.predictions import (
    DEV_PREDICTIONS_FILE,
    DevPrediction,
    write_dev_predictions,
)
from subledger.backends.rows import LabelledRow, read_rows
from subledger.backends.threshold import Decision, decide, select_threshold
from subledger.core import (
    ErrorCode,
    SubledgerError,
    atomic_write_bytes,
    canonical_json,
    sha256_file,
)

__all__ = ["BACKEND_NAME", "METHODS", "LocalCpuBackend"]

BACKEND_NAME: Final = "local-cpu"
METHODS: Final = ("majority", "keyword_rules", "payee_lookup", "tfidf_logreg")
_VERSION: Final = "1"
_LABELS = TypeAdapter(list[str])


class _Params(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    text_fields: str = Field(min_length=1)
    label_field: str = Field(min_length=1)
    labels_json: str
    payee_field: str = Field(min_length=1)
    max_accepted_error: str
    n_features_log2: int = Field(default=16, ge=1, le=24)
    ngram_max: int = Field(default=2, ge=1)
    c_milli: int = Field(default=1000, ge=1)
    max_iter: int = Field(default=200, ge=1)


@dataclass(frozen=True, slots=True)
class _Settings:
    params: _Params
    text_fields: list[str]
    labels: list[str]


@dataclass(frozen=True, slots=True)
class _Trained:
    n_train: int
    dev: list[tuple[float, bool]]  # (confidence, correct), in row_id order


@dataclass(frozen=True, slots=True)
class _Job:
    spec: JobSpec
    settings: _Settings
    trained: _Trained | None  # None when the job failed
    error: str | None


def _settings(job: JobSpec) -> _Settings:
    try:
        params = _Params.model_validate(job.params)
        labels = _LABELS.validate_json(params.labels_json)
        limit = Fraction(params.max_accepted_error)
    except (ValidationError, ValueError, ZeroDivisionError) as err:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Job params are not valid.") from err
    if not labels or len(set(labels)) != len(labels) or not 0 <= limit <= 1:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Job params are not valid.")
    return _Settings(params, params.text_fields.split(","), labels)


def _train_rows(rows: list[LabelledRow]) -> list[TrainRow]:
    return [(row.inputs, row.label) for row in rows]


class LocalCpuBackend:
    def __init__(self, project_root: Path) -> None:
        self._root = project_root
        self._jobs: dict[str, _Job] = {}

    def capabilities(self) -> Capabilities:
        return Capabilities(
            name=BACKEND_NAME,
            version=_VERSION,
            data_leaves_machine=False,
            requires_network=False,
            methods=list(METHODS),
            hardware=["cpu"],
            max_params=MAX_PARAMS,
            supports_cancel=True,
            supports_logs=True,
            ready=True,  # readiness reporting for a missing extra is REQ-009-08 (M1)
            not_ready_reason=None,
        )

    def estimate(self, job: JobSpec) -> CostEstimate:
        return CostEstimate(
            quote_micro_usd=0, confidence="exact", basis="local cpu, no vendor cost"
        )

    def submit(self, job: JobSpec) -> JobHandle:
        if job.method not in METHODS:
            raise SubledgerError(ErrorCode.E_VALIDATION, "Unknown training method.")
        settings = _settings(job)
        if job.method == "tfidf_logreg":
            require_sklearn()
        handle = JobHandle(backend=BACKEND_NAME, handle_id="lc_" + job_spec_id(job)[3:])
        try:
            trained = self._train(job, settings)
        except Exception as err:  # noqa: BLE001 - SPEC-009 1.4: `status` reports the class
            self._jobs[handle.handle_id] = _Job(job, settings, None, type(err).__name__)
        else:
            self._jobs[handle.handle_id] = _Job(job, settings, trained, None)
        return handle

    def status(self, handle: JobHandle) -> JobStatus:
        job = self._job(handle)
        return JobStatus(
            state="failed" if job.trained is None else "succeeded",
            progress=None,
            cost_micro_usd=0,
            message=job.error,
        )

    def logs(self, handle: JobHandle, offset: int = 0) -> LogChunk:
        self._job(handle)
        return LogChunk(lines=[], next_offset=offset)

    def cancel(self, handle: JobHandle) -> None:
        self._job(handle)  # every known job is already terminal

    def fetch_artifacts(self, handle: JobHandle, dest: Path) -> ArtifactManifest:
        job = self._job(handle)
        trained = job.trained
        if trained is None:
            raise SubledgerError(ErrorCode.E_JOB_FAILED, f"The job failed: {job.error}.")
        source = self._root / job.spec.output_dir
        dest.mkdir(parents=True, exist_ok=True)
        names = [*MODEL_FILES[job.spec.method], DEV_PREDICTIONS_FILE]
        if source.resolve() != dest.resolve():
            for name in names:
                shutil.copyfile(source / name, dest / name)
        self._write_decision(job.settings, trained, dest)
        files = [
            ArtifactFile(
                path=name, sha256=sha256_file(dest / name), bytes=(dest / name).stat().st_size
            )
            for name in sorted([*names, DECISION_FILE])
        ]
        manifest = ArtifactManifest(
            format_version=1,
            files=files,
            base_model=job.spec.base_model,
            method=job.spec.method,
            adapter_format="safetensors" if job.spec.method == "tfidf_logreg" else "json",
            predictor=BACKEND_NAME,
            label_field=job.settings.params.label_field,
            labels=job.settings.labels,
            trained_on={
                "dataset_hash": job.spec.dataset_hash,
                "n_train": trained.n_train,
                "n_dev": len(trained.dev),
                "dev_correct": sum(correct for _, correct in trained.dev),
            },
        )
        atomic_write_bytes(dest / MANIFEST_FILE, canonical_json(manifest.model_dump(mode="json")))
        return manifest

    def _job(self, handle: JobHandle) -> _Job:
        job = self._jobs.get(handle.handle_id)
        if job is None:
            raise SubledgerError(ErrorCode.E_JOB_NOT_FOUND, "No job has this handle.")
        return job

    def _write_decision(self, settings: _Settings, trained: _Trained, dest: Path) -> None:
        limit = settings.params.max_accepted_error
        threshold = select_threshold(trained.dev, limit)
        accepted = [correct for confidence, correct in trained.dev if decide(confidence, threshold)]
        decision = Decision(
            threshold=threshold,
            max_accepted_error=limit,
            n_dev=len(trained.dev),
            dev_accepted=len(accepted),
            dev_errors=accepted.count(False),
        )
        atomic_write_bytes(dest / DECISION_FILE, canonical_json(decision.model_dump()))

    def _train(self, job: JobSpec, settings: _Settings) -> _Trained:
        label_field = settings.params.label_field
        train = read_rows(self._root / job.train_path, label_field, settings.labels)
        dev = read_rows(self._root / job.dev_path, label_field, settings.labels)
        if not train:
            raise SubledgerError(ErrorCode.E_VALIDATION, "The train file has no rows.")
        out_dir = self._root / job.output_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        self._fit(job, settings, _train_rows(train), out_dir)
        model = load_model(out_dir, job.method)
        predictions: list[DevPrediction] = []
        outcomes: list[tuple[float, bool]] = []
        for row in dev:
            label, confidence = model.predict_one(row.inputs)
            predictions.append(DevPrediction(row.row_id, label, confidence))
            outcomes.append((confidence, label == row.label))
        write_dev_predictions(out_dir / DEV_PREDICTIONS_FILE, predictions)
        return _Trained(len(train), outcomes)

    def _fit(self, job: JobSpec, settings: _Settings, rows: list[TrainRow], out_dir: Path) -> None:
        params = settings.params
        if job.method == "tfidf_logreg":
            tfidf = TfidfParams(
                params.n_features_log2, params.ngram_max, params.c_milli, params.max_iter
            )
            fit_tfidf(rows, settings.text_fields, out_dir, tfidf, job.seed)
            return
        if job.method == "majority":
            content = build_majority(rows, settings.labels)
        elif job.method == "keyword_rules":
            content = build_keyword_rules(rows, settings.labels, settings.text_fields)
        else:
            content = build_payee_lookup(rows, settings.labels, params.payee_field)
        atomic_write_bytes(
            out_dir / MODEL_FILES[job.method][0], canonical_json(content.model_dump(mode="json"))
        )
