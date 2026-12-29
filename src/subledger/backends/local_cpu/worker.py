"""The detached `local-cpu` worker: `python -m subledger.backends.local_cpu.worker ROOT HANDLE`.

It reads the `JobSpec` from stdin, holds the job lock, checks the data files, trains, writes the
artifacts and their manifest to `output_dir` and records how the job ended. It reads the train and
dev files of the job and no other data.
"""

import os
import platform
import sys
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path
from typing import Final

from subledger.backends.base import (
    MANIFEST_FILE,
    ArtifactFile,
    ArtifactManifest,
    JobSpec,
    resolve_output_dir,
)
from subledger.backends.local_cpu import jobfiles
from subledger.backends.local_cpu.baselines import (
    TrainRow,
    build_keyword_rules,
    build_majority,
    build_payee_lookup,
)
from subledger.backends.local_cpu.featurizer import InputSettings
from subledger.backends.local_cpu.params import Settings, load_settings
from subledger.backends.local_cpu.predictor import MODEL_FILES, load_model
from subledger.backends.local_cpu.train import TfidfParams, fit_tfidf
from subledger.backends.predictions import (
    DEV_PREDICTIONS_FILE,
    DevPrediction,
    write_dev_predictions,
)
from subledger.backends.proc import hold_lock
from subledger.backends.rows import read_rows
from subledger.core import atomic_write_bytes, canonical_json, sha256_file

__all__ = ["main"]

# A status probe may hold the lock for an instant, so the worker waits for it.
_LOCK_WAIT_SECONDS: Final = 5.0
_LIBRARIES: Final = ("scikit-learn", "numpy", "scipy")  # they decide the fitted numbers


def main(argv: Sequence[str]) -> int:
    """Run the job `argv[1]` of the project at `argv[0]`. Return the exit code."""
    project_root, handle_id = Path(argv[0]), argv[1]
    directory = jobfiles.job_dir(project_root, handle_id)
    with hold_lock(directory / jobfiles.LOCK_FILE, wait_seconds=_LOCK_WAIT_SECONDS) as taken:
        if not taken:
            return 1
        jobfiles.write_started(directory, os.getpid())
        if (directory / jobfiles.CANCEL_FILE).exists():
            return 0  # cancelled while this process was starting
        try:
            spec = JobSpec.model_validate_json(sys.stdin.buffer.read())
            jobfiles.append_log(directory, f"started method={spec.method}")
            done = _train(project_root, spec, directory)
        except Exception as err:  # noqa: BLE001 - SPEC-009 1.4: `status` reports the class
            done = jobfiles.Done(state="failed", message=type(err).__name__)
        jobfiles.append_log(directory, f"state={done.state}")
        jobfiles.write_done(directory, done)
    return 0


def _train(project_root: Path, spec: JobSpec, directory: Path) -> jobfiles.Done:
    inputs = ((spec.train_path, spec.train_sha256), (spec.dev_path, spec.dev_sha256))
    if any(sha256_file(project_root / path) != expected for path, expected in inputs):
        return jobfiles.Done(state="failed", message="dataset_hash_mismatch")
    settings = load_settings(spec)
    label_field = settings.params.label_field
    train = read_rows(project_root / spec.train_path, label_field, settings.labels)
    dev = read_rows(project_root / spec.dev_path, label_field, settings.labels)
    if not train:
        return jobfiles.Done(state="failed", message="empty_train_file")
    jobfiles.append_log(directory, f"rows n_train={len(train)} n_dev={len(dev)}")
    out_dir = resolve_output_dir(project_root, spec.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    _fit(spec, settings, [(row.inputs, row.label) for row in train], out_dir)
    model = load_model(out_dir, spec.method)
    predictions: list[DevPrediction] = []
    outcomes: list[tuple[float, bool]] = []
    for row in dev:
        label, confidence = model.predict_one(row.inputs)
        predictions.append(DevPrediction(row.row_id, label, confidence))
        outcomes.append((confidence, label == row.label))
    write_dev_predictions(out_dir / DEV_PREDICTIONS_FILE, predictions)
    _write_manifest(spec, settings, len(train), outcomes, out_dir)
    return jobfiles.Done(state="succeeded", dev=outcomes)


def _write_manifest(
    spec: JobSpec, settings: Settings, n_train: int, dev: list[tuple[float, bool]], out_dir: Path
) -> None:
    """The manifest of the trained files. `fetch_artifacts` adds the decision file to it."""
    names = sorted([*MODEL_FILES[spec.method], DEV_PREDICTIONS_FILE])
    manifest = ArtifactManifest(
        format_version=1,
        files=[
            ArtifactFile(
                path=name,
                sha256=sha256_file(out_dir / name),
                bytes=(out_dir / name).stat().st_size,
            )
            for name in names
        ],
        base_model=spec.base_model,
        method=spec.method,
        adapter_format="safetensors" if spec.method == "tfidf_logreg" else "json",
        predictor=spec.backend,
        library_versions={
            "python": platform.python_version(),
            **{name: version(name) for name in _LIBRARIES},
        },
        seeds={"seed": spec.seed},
        label_field=settings.params.label_field,
        labels=settings.labels,
        trained_on={
            "dataset_hash": spec.dataset_hash,
            "n_train": n_train,
            "n_dev": len(dev),
            "dev_correct": sum(correct for _, correct in dev),
        },
    )
    atomic_write_bytes(out_dir / MANIFEST_FILE, canonical_json(manifest.model_dump(mode="json")))


def _fit(spec: JobSpec, settings: Settings, rows: list[TrainRow], out_dir: Path) -> None:
    params = settings.params
    if spec.method == "tfidf_logreg":
        inputs = InputSettings(
            params.char_ngram_min,
            params.char_ngram_max,
            params.keep_accents,
            params.money_field,
            params.date_field,
        )
        tfidf = TfidfParams(
            params.n_features_log2, params.ngram_max, params.c_milli, params.max_iter, inputs
        )
        fit_tfidf(rows, settings.text_fields, out_dir, tfidf, spec.seed)
        return
    if spec.method == "majority":
        content = build_majority(rows, settings.labels)
    elif spec.method == "keyword_rules":
        content = build_keyword_rules(rows, settings.labels, settings.text_fields)
    else:
        content = build_payee_lookup(rows, settings.labels, params.payee_field)
    atomic_write_bytes(
        out_dir / MODEL_FILES[spec.method][0], canonical_json(content.model_dump(mode="json"))
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
