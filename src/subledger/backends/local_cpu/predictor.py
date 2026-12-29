"""Load a `local-cpu` artifact and predict. numpy, safetensors and JSON only; no sklearn."""

import importlib
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Final, Protocol

from pydantic import BaseModel, ValidationError

from subledger.backends.base import ArtifactManifest
from subledger.backends.local_cpu.baselines import (
    MajorityFile,
    PayeeFile,
    RulesFile,
    payee_of,
)
from subledger.backends.local_cpu.featurizer import (
    apply_idf,
    hashed_row,
    row_text,
    tokenize,
)
from subledger.backends.local_cpu.match_baselines import (
    BASELINE_FILES,
    LinksPredictor,
    load_links_predictor,
)
from subledger.backends.local_cpu.pair_model import PAIR_MODEL_FILE, PairModel, PairModelFile
from subledger.backends.local_cpu.train import FEATURIZER_FILE, WEIGHTS_FILE, FeaturizerFile
from subledger.core import ErrorCode, JsonValue, SubledgerError

if TYPE_CHECKING:
    import numpy as np
    from numpy.typing import NDArray

__all__ = [
    "MODEL_FILES",
    "LocalPredictor",
    "Model",
    "load_local_predictor",
    "load_model",
]

MODEL_FILES: Final[dict[str, tuple[str, ...]]] = {
    "majority": ("majority.json",),
    "keyword_rules": ("rules.json",),
    "payee_lookup": ("payee.json",),
    "tfidf_logreg": (WEIGHTS_FILE, FEATURIZER_FILE),
    "pair_logreg": (PAIR_MODEL_FILE,),
    **{method: (name,) for method, name in BASELINE_FILES.items()},
}


class Model(Protocol):
    @property
    def classes(self) -> Sequence[str]:
        """Every label this model can return."""
        ...

    def predict_one(self, row: Mapping[str, JsonValue]) -> tuple[str, float]: ...


class _Majority:
    def __init__(self, data: MajorityFile) -> None:
        self._data = data
        self.classes = [data.label]

    def predict_one(self, row: Mapping[str, JsonValue]) -> tuple[str, float]:
        return self._data.label, self._data.share_num / self._data.share_den


class _Rules:
    def __init__(self, data: RulesFile) -> None:
        self._data = data
        self.classes = [data.fallback, *(rule.label for rule in data.rules)]

    def predict_one(self, row: Mapping[str, JsonValue]) -> tuple[str, float]:
        tokens = set(tokenize(row_text(row, self._data.text_fields)))
        for rule in self._data.rules:
            if rule.token in tokens:
                return rule.label, rule.num / rule.den
        return self._data.fallback, self._data.fallback_share_num / self._data.fallback_share_den


class _Payee:
    def __init__(self, data: PayeeFile) -> None:
        self._data = data
        self.classes = [data.fallback, *(entry.label for entry in data.entries.values())]

    def predict_one(self, row: Mapping[str, JsonValue]) -> tuple[str, float]:
        entry = self._data.entries.get(payee_of(row, self._data.payee_field))
        if entry is None:  # unseen or empty key: confidence 0.0 sends it to review
            return self._data.fallback, 0.0
        return entry.label, entry.num / entry.den


class _Tfidf:
    def __init__(
        self,
        data: FeaturizerFile,
        coef: "NDArray[np.float32]",
        intercept: "NDArray[np.float32]",
        idf: "NDArray[np.float32]",
    ) -> None:
        self._data = data
        self._coef = coef
        self._intercept = intercept
        self._idf = idf
        self.classes = data.classes

    def predict_one(self, row: Mapping[str, JsonValue]) -> tuple[str, float]:
        np = importlib.import_module("numpy")
        counts = hashed_row(
            row,
            self._data.text_fields,
            n_features_log2=self._data.n_features_log2,
            ngram_max=self._data.ngram_max,
            inputs=self._data.input_settings(),
        )
        vector = apply_idf(counts, self._idf)
        columns = np.array(list(vector), dtype=np.int64)
        values = np.array(list(vector.values()), dtype=np.float64)
        scores = self._intercept.astype(np.float64) + (
            self._coef[:, columns].astype(np.float64) @ values
        )
        exp = np.exp(scores - scores.max())
        probabilities = exp / exp.sum()
        best = int(probabilities.argmax())
        return self._data.classes[best], min(1.0, max(0.0, float(probabilities[best])))


class LocalPredictor:
    def __init__(self, manifest: ArtifactManifest, model: Model) -> None:
        self.manifest = manifest
        self._model = model

    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]:
        results: list[dict[str, JsonValue]] = []
        for row in inputs:
            label, confidence = self._model.predict_one(row)
            results.append({"label": label, "confidence": confidence})
        return results


def _read[T: BaseModel](path: Path, model: type[T]) -> T:
    try:
        return model.model_validate_json(path.read_bytes())
    except (OSError, ValidationError) as err:
        raise SubledgerError(ErrorCode.E_VALIDATION, f"Cannot read {path.name}.") from err


def load_model(artifact_dir: Path, method: str) -> Model:
    """Read the model files of one method. The caller has verified them."""
    if method == "majority":
        return _Majority(_read(artifact_dir / "majority.json", MajorityFile))
    if method == "keyword_rules":
        return _Rules(_read(artifact_dir / "rules.json", RulesFile))
    if method == "payee_lookup":
        return _Payee(_read(artifact_dir / "payee.json", PayeeFile))
    if method == "tfidf_logreg":
        data = _read(artifact_dir / FEATURIZER_FILE, FeaturizerFile)
        safetensors = importlib.import_module("safetensors.numpy")
        tensors = safetensors.load_file(artifact_dir / WEIGHTS_FILE)
        return _Tfidf(data, tensors["coef"], tensors["intercept"], tensors["idf"])
    if method == "pair_logreg":
        return PairModel(_read(artifact_dir / PAIR_MODEL_FILE, PairModelFile))
    raise SubledgerError(ErrorCode.E_VALIDATION, "Unknown method in the artifact.")


def load_local_predictor(
    artifact_dir: Path, manifest: ArtifactManifest
) -> LocalPredictor | LinksPredictor:
    """Build the predictor for a verified artifact directory."""
    if manifest.method in BASELINE_FILES:
        return load_links_predictor(artifact_dir, manifest)
    listed = {entry.path for entry in manifest.files}
    if not set(MODEL_FILES.get(manifest.method, ())) <= listed:
        raise SubledgerError(ErrorCode.E_VALIDATION, "artifact_hash_mismatch")
    model = load_model(artifact_dir, manifest.method)
    if not set(model.classes) <= set(manifest.labels):
        raise SubledgerError(ErrorCode.E_VALIDATION, "Artifact holds a label outside the task.")
    return LocalPredictor(manifest, model)
