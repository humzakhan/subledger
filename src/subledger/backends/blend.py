"""The `blend` artifact: two models joined by a fixed weight (SPEC-017 section 1.5).

`members.json` names two sibling artifacts of the same run, the SHA-256 of their manifests and the
weight of the first, so the manifest of this artifact fixes all three. Its one threshold is chosen
on the dev rows after the blend.
"""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Annotated, Final

from pydantic import BaseModel, ConfigDict, Field, JsonValue, ValidationError

from subledger.backends.base import (
    DECISION_FILE,
    MANIFEST_FILE,
    ArtifactFile,
    ArtifactManifest,
    Predictor,
    verify_manifest,
)
from subledger.backends.predictions import (
    DEV_PREDICTIONS_FILE,
    DevPrediction,
    read_dev_predictions,
    write_dev_predictions,
)
from subledger.backends.registry import load_predictor, read_listed_manifest
from subledger.backends.rows import read_rows
from subledger.backends.threshold import write_decision
from subledger.core import (
    ErrorCode,
    SubledgerError,
    atomic_write_bytes,
    canonical_json,
    sha256_bytes,
    sha256_file,
)

__all__ = ["BLEND", "BLEND_SECOND", "build_blend", "combine", "load_blend"]

BLEND: Final = "blend"  # the method and the artifact directory
BLEND_SECOND: Final = "blend_second"  # the artifact directory of the second model
_PREDICTOR: Final = "blend"
_MEMBERS_FILE: Final = "members.json"


class _Member(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    rung: Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*$")]
    manifest_sha256: str


class _Members(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    first: _Member
    second: _Member
    first_percent: Annotated[int, Field(ge=0, le=100)]


def combine(
    first: tuple[str, float], second: tuple[str, float], first_percent: int
) -> tuple[str, float]:
    """Join two `(label, confidence)` answers. The build and the predictor both use it.

    The score of a label is the weighted confidence of the members that chose it. The highest
    score wins and is the confidence. A tie goes to the first model, at a weight of 0 to the second.
    """
    # At the ends one member alone answers, with its confidence unrounded.
    if first_percent == 100:  # noqa: PLR2004 - percent
        return first
    if first_percent == 0:
        return second
    scores = {first[0]: first_percent * first[1]}
    scores[second[0]] = scores.get(second[0], 0.0) + (100 - first_percent) * second[1]
    label = max(scores, key=scores.__getitem__)  # of equal scores, the first model's
    return label, min(1.0, scores[label] / 100)


def _member(artifacts: Path, rung: str) -> _Member:
    return _Member(rung=rung, manifest_sha256=sha256_file(artifacts / rung / MANIFEST_FILE))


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
    if not 0 <= first_percent <= 100:  # noqa: PLR2004 - percent
        raise SubledgerError(ErrorCode.E_VALIDATION, "The blend percent is not from 0 to 100.")
    one = verify_manifest(artifacts / first)
    other = verify_manifest(artifacts / second)
    if one.labels != other.labels or one.label_field != other.label_field:
        raise SubledgerError(ErrorCode.E_VALIDATION, "The two members have different labels.")
    ones = {p.row_id: p for p in read_dev_predictions(artifacts / first / DEV_PREDICTIONS_FILE)}
    others = {p.row_id: p for p in read_dev_predictions(artifacts / second / DEV_PREDICTIONS_FILE)}
    truths = read_rows(dev_path, one.label_field, one.labels)
    if not ones.keys() == others.keys() == {row.row_id for row in truths}:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Dev predictions and dev rows do not match.")

    predictions: list[DevPrediction] = []
    outcomes: list[tuple[float, bool]] = []
    for row in truths:
        a, b = ones[row.row_id], others[row.row_id]
        label, confidence = combine((a.label, a.confidence), (b.label, b.confidence), first_percent)
        predictions.append(DevPrediction(row.row_id, label, confidence))
        outcomes.append((confidence, label == row.label))

    out_dir = artifacts / BLEND
    out_dir.mkdir()
    members = _Members(
        first=_member(artifacts, first),
        second=_member(artifacts, second),
        first_percent=first_percent,
    )
    atomic_write_bytes(out_dir / _MEMBERS_FILE, canonical_json(members.model_dump()))
    write_dev_predictions(out_dir / DEV_PREDICTIONS_FILE, predictions)
    write_decision(max_accepted_error, outcomes, out_dir)
    files = [out_dir / name for name in (DECISION_FILE, DEV_PREDICTIONS_FILE, _MEMBERS_FILE)]
    manifest = one.model_copy(
        update={
            "files": [
                ArtifactFile(path=path.name, sha256=sha256_file(path), bytes=path.stat().st_size)
                for path in files
            ],
            "method": BLEND,
            "adapter_format": "json",
            "predictor": _PREDICTOR,
            "trained_on": {
                **one.trained_on,
                "dev_correct": sum(correct for _, correct in outcomes),
            },
        }
    )
    atomic_write_bytes(out_dir / MANIFEST_FILE, canonical_json(manifest.model_dump(mode="json")))
    return out_dir


def _answer(output: Mapping[str, JsonValue]) -> tuple[str, float]:
    label, confidence = output["label"], output["confidence"]
    assert isinstance(label, str)  # noqa: S101 - the Predictor contract
    assert isinstance(confidence, float | int)  # noqa: S101 - the Predictor contract
    return label, confidence


class _Blend:
    def __init__(
        self,
        manifest: ArtifactManifest,
        first: Predictor,
        second: Predictor,
        first_percent: int,
    ) -> None:
        self.manifest = manifest
        self._first = first
        self._second = second
        self._first_percent = first_percent

    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]:
        outputs: list[dict[str, JsonValue]] = []
        for a, b in zip(self._first.predict(inputs), self._second.predict(inputs), strict=True):
            label, confidence = combine(_answer(a), _answer(b), self._first_percent)
            outputs.append({"label": label, "confidence": confidence})
        return outputs


def _checked(artifacts: Path, member: _Member) -> tuple[Path, ArtifactManifest]:
    """The directory of a member and its manifest, from bytes that have the recorded hash."""
    directory = artifacts / member.rung
    return directory, read_listed_manifest(directory, member.manifest_sha256)


def load_blend(artifact_dir: Path, manifest: ArtifactManifest) -> Predictor:
    """Load both members. A member that changed since the build raises `E_VALIDATION`."""
    listed = {entry.path: entry.sha256 for entry in manifest.files}
    try:
        if _MEMBERS_FILE not in listed:
            raise FileNotFoundError
        content = (artifact_dir / _MEMBERS_FILE).read_bytes()
        if sha256_bytes(content) != listed[_MEMBERS_FILE]:
            raise FileNotFoundError
        members = _Members.model_validate_json(content)
    except (OSError, ValidationError):
        raise SubledgerError(ErrorCode.E_VALIDATION, "artifact_hash_mismatch") from None
    first = _checked(artifact_dir.parent, members.first)
    second = _checked(artifact_dir.parent, members.second)
    return _Blend(manifest, load_predictor(*first), load_predictor(*second), members.first_percent)
