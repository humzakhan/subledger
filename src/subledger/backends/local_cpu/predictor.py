"""Load a `local-cpu` artifact and predict. numpy, safetensors and JSON only; no sklearn."""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Protocol

from subledger.backends.base import ArtifactManifest
from subledger.core import JsonValue

__all__ = ["LocalPredictor", "Model", "load_local_predictor", "load_model"]


class Model(Protocol):
    def predict_one(self, row: Mapping[str, JsonValue]) -> tuple[str, float]: ...


class LocalPredictor:
    def __init__(self, manifest: ArtifactManifest, model: Model) -> None:
        self.manifest = manifest
        self._model = model

    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]:
        raise NotImplementedError


def load_model(artifact_dir: Path, method: str) -> Model:
    """Read the model files of one method. The caller has verified them."""
    raise NotImplementedError


def load_local_predictor(artifact_dir: Path, manifest: ArtifactManifest) -> LocalPredictor:
    """Build the predictor for a verified artifact directory."""
    raise NotImplementedError
