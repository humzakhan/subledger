"""The `blend` artifact: two models joined by a fixed weight (SPEC-017 section 1.5)."""

from pathlib import Path
from typing import Final

from subledger.backends.base import ArtifactManifest, Predictor
from subledger.core import ErrorCode, SubledgerError

__all__ = ["BLEND", "BLEND_SECOND", "build_blend", "load_blend"]

BLEND: Final = "blend"  # the method and the artifact directory
BLEND_SECOND: Final = "blend_second"  # the artifact directory of the second model


def build_blend(  # noqa: PLR0913 - two members, their weight and what fits the threshold
    artifacts: Path,
    first: str,
    second: str,
    *,
    first_percent: int,
    dev_path: Path,
    max_accepted_error: str,
) -> Path:
    """Write `artifacts/blend` from two finished sibling artifacts. It trains nothing."""
    raise SubledgerError(ErrorCode.E_VALIDATION, "A blend is not built yet.")


def load_blend(artifact_dir: Path, manifest: ArtifactManifest) -> Predictor:
    """Load both members. A member that changed since the build raises `E_VALIDATION`."""
    raise SubledgerError(ErrorCode.E_VALIDATION, "A blend is not built yet.")
