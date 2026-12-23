"""`FakeBackend`: a configurable in-process backend that trains nothing (SPEC-009 1.5).

A job advances one step per `status` call, so tests control time. There is no clock and no
randomness: the same calls give the same states, costs and artifacts.
"""

import importlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, Literal, override

from pydantic import TypeAdapter

from subledger.backends.base import (
    DECISION_FILE,
    MANIFEST_FILE,
    MAX_PARAMS,
    TERMINAL_STATES,
    ArtifactFile,
    ArtifactManifest,
    Capabilities,
    CostEstimate,
    JobHandle,
    JobSpec,
    JobStatus,
    LogChunk,
    Predictor,
    job_spec_id,
    resolve_output_dir,
)
from subledger.backends.predictions import (
    DEV_PREDICTIONS_FILE,
    DevPrediction,
    write_dev_predictions,
)
from subledger.backends.rows import read_rows
from subledger.backends.threshold import Decision
from subledger.core import (
    ErrorCode,
    JsonValue,
    SubledgerError,
    atomic_write_bytes,
    canonical_json,
    sha256_file,
)

__all__ = ["BACKEND_NAME", "FakeBackend", "load_fake_predictor"]

BACKEND_NAME: Final = "fake"
_WEIGHTS_FILE: Final = "weights.safetensors"
_LABELS = TypeAdapter(list[str])
_State = Literal["queued", "running", "succeeded", "failed", "cancelled"]


@dataclass(slots=True)
class _Job:
    spec: JobSpec
    hashes_match: bool
    state: _State = "queued"
    polls: int = 0
    message: str | None = None
    lines: list[str] = field(default_factory=list[str])


class FakeBackend:
    """Without options, a job is `queued`, then `running`, then `succeeded` on the third poll.

    `cost_steps` is the cost reported at each poll; the last step repeats and the reported cost
    never passes the job's cap. `fail_at` fails the job at that poll. With
    `transient_error_on_submit` the first `submit` raises `E_BACKEND_TRANSIENT`.
    """

    def __init__(  # noqa: PLR0913 - the options of SPEC-009 1.5
        self,
        project_root: Path,
        *,
        data_leaves_machine: bool = False,
        quote_micro_usd: int = 0,
        cost_steps: Sequence[int] = (),
        fail_at: int | None = None,
        transient_error_on_submit: bool = False,
        finish_after_polls: int = 3,
    ) -> None:
        self._root = project_root
        self._leaves = data_leaves_machine
        self._quote = quote_micro_usd
        self._cost_steps = tuple(cost_steps)
        self._fail_at = fail_at
        self._transient = transient_error_on_submit
        self._finish = finish_after_polls
        self._jobs: dict[str, _Job] = {}

    def capabilities(self) -> Capabilities:
        return Capabilities(
            name=BACKEND_NAME,
            version="1",
            data_leaves_machine=self._leaves,
            requires_network=self._leaves,
            methods=[BACKEND_NAME],
            hardware=["cpu"],
            max_params=MAX_PARAMS,
            supports_cancel=True,
            supports_logs=True,
            ready=True,
            not_ready_reason=None,
        )

    def estimate(self, job: JobSpec) -> CostEstimate:
        return CostEstimate(quote_micro_usd=self._quote, confidence="exact", basis="fake backend")

    def submit(self, job: JobSpec) -> JobHandle:
        resolve_output_dir(self._root, job.output_dir)
        if self._transient:
            self._transient = False
            raise SubledgerError(ErrorCode.E_BACKEND_TRANSIENT, "Injected transient error.")
        if self.estimate(job).quote_micro_usd > job.budget_cap_micro_usd:
            raise SubledgerError(
                ErrorCode.E_BUDGET_WOULD_EXCEED, "The quote is above the budget cap."
            )
        handle = JobHandle(backend=BACKEND_NAME, handle_id="fk_" + job_spec_id(job)[3:])
        hashes_match = all(
            sha256_file(self._root / path) == expected
            for path, expected in (
                (job.train_path, job.train_sha256),
                (job.dev_path, job.dev_sha256),
            )
        )
        self._jobs[handle.handle_id] = _Job(job, hashes_match, lines=["submitted"])
        return handle

    def status(self, handle: JobHandle) -> JobStatus:
        job = self._job(handle)
        if job.state not in TERMINAL_STATES:
            job.polls += 1
            self._advance(job)
            job.lines.append(f"poll={job.polls} state={job.state}")
        return JobStatus(
            state=job.state,
            progress=(min(job.polls, self._finish), self._finish),
            cost_micro_usd=self._cost(job),
            message=job.message,
        )

    def logs(self, handle: JobHandle, offset: int = 0) -> LogChunk:
        lines = self._job(handle).lines
        start = max(offset, 0)
        return LogChunk(lines=lines[start:], next_offset=max(start, len(lines)))

    def cancel(self, handle: JobHandle) -> None:
        job = self._job(handle)
        if job.state not in TERMINAL_STATES:
            job.state = "cancelled"
            job.lines.append("cancelled")

    def fetch_artifacts(self, handle: JobHandle, dest: Path) -> ArtifactManifest:
        job = self._job(handle)
        if job.state == "cancelled":
            raise SubledgerError(ErrorCode.E_JOB_CANCELLED, "The job was cancelled.")
        if job.state == "failed":
            raise SubledgerError(ErrorCode.E_JOB_FAILED, f"The job failed: {job.message}.")
        if job.state != "succeeded":
            raise SubledgerError(ErrorCode.E_JOB_NOT_FINISHED, "The job has not finished.")
        return _write_artifacts(self._root, job.spec, dest)

    def _advance(self, job: _Job) -> None:
        if self._fail_at is not None and job.polls >= self._fail_at:
            job.state, job.message = "failed", "injected_failure"
        elif job.polls >= self._finish:
            if job.hashes_match:
                job.state = "succeeded"
            else:
                job.state, job.message = "failed", "dataset_hash_mismatch"
        elif job.polls > 1:
            job.state = "running"

    def _cost(self, job: _Job) -> int:
        if not self._cost_steps or job.polls == 0:
            return 0
        step = self._cost_steps[min(job.polls, len(self._cost_steps)) - 1]
        return min(step, job.spec.budget_cap_micro_usd)

    def _job(self, handle: JobHandle) -> _Job:
        job = self._jobs.get(handle.handle_id)
        if job is None:
            raise SubledgerError(ErrorCode.E_JOB_NOT_FOUND, "No job has this handle.")
        return job


def _write_artifacts(project_root: Path, spec: JobSpec, dest: Path) -> ArtifactManifest:
    """A stub weight file, predictions of the first label for every dev row, and the manifest."""
    label_field = str(spec.params["label_field"])
    labels = _LABELS.validate_json(str(spec.params["labels_json"]))
    train = read_rows(project_root / spec.train_path, label_field, labels)
    dev = read_rows(project_root / spec.dev_path, label_field, labels)
    dest.mkdir(parents=True, exist_ok=True)
    np = importlib.import_module("numpy")
    safetensors = importlib.import_module("safetensors.numpy")
    safetensors.save_file({"stub": np.zeros(1, dtype=np.float32)}, dest / _WEIGHTS_FILE)
    write_dev_predictions(
        dest / DEV_PREDICTIONS_FILE,
        [DevPrediction(row.row_id, labels[0], 1.0) for row in dev],
    )
    # No threshold: every row of a model that learned nothing goes to review.
    decision = Decision(
        threshold=None, max_accepted_error="0", n_dev=len(dev), dev_accepted=0, dev_errors=0
    )
    atomic_write_bytes(dest / DECISION_FILE, canonical_json(decision.model_dump()))
    names = sorted([_WEIGHTS_FILE, DEV_PREDICTIONS_FILE, DECISION_FILE])
    manifest = ArtifactManifest(
        format_version=1,
        files=[
            ArtifactFile(
                path=name, sha256=sha256_file(dest / name), bytes=(dest / name).stat().st_size
            )
            for name in names
        ],
        base_model=spec.base_model,
        method=spec.method,
        adapter_format="safetensors",
        predictor=BACKEND_NAME,
        label_field=label_field,
        labels=labels,
        trained_on={
            "dataset_hash": spec.dataset_hash,
            "n_train": len(train),
            "n_dev": len(dev),
            "dev_correct": sum(row.label == labels[0] for row in dev),
        },
    )
    atomic_write_bytes(dest / MANIFEST_FILE, canonical_json(manifest.model_dump(mode="json")))
    return manifest


class _FakePredictor(Predictor):
    def __init__(self, manifest: ArtifactManifest) -> None:
        self.manifest = manifest

    @override
    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]:
        return [{"label": self.manifest.labels[0], "confidence": 1.0} for _ in inputs]


def load_fake_predictor(artifact_dir: Path, manifest: ArtifactManifest) -> Predictor:
    """The predictor of a fake artifact: the first label, whatever the input."""
    return _FakePredictor(manifest)
