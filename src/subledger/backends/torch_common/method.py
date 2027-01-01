"""The shape of one training method, its saved settings and its predictor.

A method trains from a `TrainJob` and writes its files. `load` builds the classifier from those
files, and training uses it for the dev rows too, so dev and later predictions share one path.
"""

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, ValidationError

from subledger.backends.base import ArtifactManifest
from subledger.backends.confidence import RankedPrediction
from subledger.backends.local_cpu.featurizer import row_text
from subledger.backends.rows import LabelledRow
from subledger.backends.torch_common.device import Dtype
from subledger.backends.torch_common.ml import Dynamic
from subledger.backends.torch_common.params import Settings
from subledger.backends.torch_common.weights import ModelSource, Weights
from subledger.core import (
    ErrorCode,
    JsonValue,
    SubledgerError,
    atomic_write_bytes,
    canonical_json,
)
from subledger.registry.models import ModelEntry, ModelKind, Quant

__all__ = [
    "CONFIG_FILE",
    "USE_ANOTHER_METHOD",
    "Classifier",
    "ClassifierPredictor",
    "Method",
    "ModelConfig",
    "TrainJob",
    "finite_confidence",
    "load_method_predictor",
    "read_config",
    "row_texts",
    "write_config",
]

CONFIG_FILE: Final = "model.json"
USE_ANOTHER_METHOD: Final = "Use another method on this machine."  # the hint of a refusal


class ModelConfig(BaseModel):
    """`model.json`: what prediction needs besides the trained tensors."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    base_model: str
    revision: str  # the base model's pinned commit at training time
    text_fields: list[str]
    classes: list[str]  # the labels the model can return
    max_length: int
    batch_size: int
    four_bit: bool = False
    dtype: Dtype = "float32"  # of the base model, or of its 4-bit compute
    instruction: str | None = None  # pair_reranker only
    # The `neighbours` head of `embedding_head` only; left out of the file for every other model.
    head: Literal["neighbours"] | None = None
    neighbours_k: int | None = None
    vector_labels: list[str] | None = None  # the label of each stored train vector, in order


@dataclass(frozen=True, slots=True)
class TrainJob:
    """What one method gets: the verified weights, the train rows and where to write."""

    settings: Settings
    weights: Weights
    train: Sequence[LabelledRow]
    out_dir: Path
    device: str  # a torch device name: "cuda", "mps" or "cpu"
    seed: int
    log: Callable[[str], None]  # counts and numbers only, never row text


class Classifier(Protocol):
    def classify(self, rows: Sequence[Mapping[str, JsonValue]]) -> list[tuple[str, float]]:
        """Return one `(label, confidence)` per row, in row order."""
        ...


@runtime_checkable
class _RankedClassifier(Protocol):
    def classify_ranked(
        self, rows: Sequence[Mapping[str, JsonValue]]
    ) -> list[RankedPrediction]: ...


@runtime_checkable
class _FrozenTextClassifier(Protocol):
    def encode_texts(self, texts: Sequence[str]) -> Dynamic: ...


@runtime_checkable
class _VectorRanking(Protocol):
    def rank_with_vectors(
        self, rows: Sequence[Mapping[str, JsonValue]]
    ) -> tuple[list[RankedPrediction], Dynamic]: ...


@dataclass(frozen=True, slots=True)
class Method:
    """One training method of a torch backend."""

    kind: ModelKind  # the kind of base model it trains on
    files: tuple[str, ...]  # the trained files, without `model.json`
    libraries: tuple[str, ...]  # distributions recorded besides the common ones
    quant: Callable[[ModelEntry, Dtype], Quant]  # the registry `memory_mb` it loads
    train: Callable[[TrainJob], dict[str, int]]  # writes `files` and `model.json`; returns seeds
    load: Callable[[Path, ModelConfig, Weights, str], Classifier]
    family: str | None = None  # the one model family it can prompt, when the prompt is its own


def row_texts(rows: Sequence[Mapping[str, JsonValue]], text_fields: Sequence[str]) -> list[str]:
    """The model input text of each row. It is data: no caller puts it in instruction position."""
    return [row_text(row, text_fields) for row in rows]


def finite_confidence(score: float) -> float:
    """A model's score as a confidence: `score`, or 1.0 when rounding put it just above.

    A score that is not a finite number is an error: `min` would turn NaN into 1.0.
    """
    if not math.isfinite(score):
        message = "The model gave a score that is not a finite number."
        raise SubledgerError(ErrorCode.E_CHECK_FAILED, message)
    return min(1.0, score)


def write_config(out_dir: Path, config: ModelConfig) -> None:
    # A setting that another method owns is left out, not written as null.
    document = config.model_dump(mode="json", exclude_none=True)
    atomic_write_bytes(out_dir / CONFIG_FILE, canonical_json(document))


def read_config(artifact_dir: Path) -> ModelConfig:
    try:
        return ModelConfig.model_validate_json((artifact_dir / CONFIG_FILE).read_bytes())
    except (OSError, ValidationError) as err:
        raise SubledgerError(ErrorCode.E_VALIDATION, f"Cannot read {CONFIG_FILE}.") from err


class ClassifierPredictor:
    """A loaded artifact as a `Predictor` (SPEC-009 1.1)."""

    def __init__(self, manifest: ArtifactManifest, classifier: Classifier) -> None:
        self.manifest = manifest
        self._classifier = classifier

    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]:
        return [
            {"label": label, "confidence": confidence}
            for label, confidence in self._classifier.classify(inputs)
        ]

    def predict_ranked(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[RankedPrediction]:
        """The ranked Classify output used only by replay confidence."""
        if not isinstance(self._classifier, _RankedClassifier):
            raise SubledgerError(ErrorCode.E_VALIDATION, "The embedding head cannot rank labels.")
        return self._classifier.classify_ranked(inputs)

    def rank_with_vectors(
        self, rows: Sequence[Mapping[str, JsonValue]]
    ) -> tuple[list[RankedPrediction], Dynamic]:
        """Run the frozen head once and keep its CPU input vectors."""
        if not isinstance(self._classifier, _VectorRanking):
            raise SubledgerError(ErrorCode.E_VALIDATION, "The classifier cannot rank with vectors.")
        return self._classifier.rank_with_vectors(rows)

    def encode_texts(self, texts: Sequence[str]) -> Dynamic:
        """Reuse the loaded, verified frozen encoder for replay category evidence."""
        if not isinstance(self._classifier, _FrozenTextClassifier):
            raise SubledgerError(ErrorCode.E_VALIDATION, "The classifier has no frozen encoder.")
        return self._classifier.encode_texts(texts)


def load_method_predictor(
    artifact_dir: Path,
    manifest: ArtifactManifest,
    methods: Mapping[str, Method],
    *,
    device: str,
    source: ModelSource,
) -> ClassifierPredictor:
    """Build the predictor of a verified artifact from the cached, hash-checked base weights."""
    method = methods.get(manifest.method)
    listed = {entry.path for entry in manifest.files}
    if method is None or not {CONFIG_FILE, *method.files} <= listed:
        raise SubledgerError(ErrorCode.E_VALIDATION, "artifact_hash_mismatch")
    config = read_config(artifact_dir)
    if not set(config.classes) <= set(manifest.labels):
        raise SubledgerError(ErrorCode.E_VALIDATION, "Artifact holds a label outside the task.")
    weights = source.verified(source.entry(config.base_model))
    if weights.entry.revision != config.revision:
        raise SubledgerError(
            ErrorCode.E_CHECK_FAILED,
            f"The artifact was trained on another revision of {config.base_model}.",
            "Train again.",
        )
    return ClassifierPredictor(manifest, method.load(artifact_dir, config, weights, device))
