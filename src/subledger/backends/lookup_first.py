"""The `lookup_first` artifact: the payee lookup answers what it is sure of, a model the rest.

It is one artifact with one threshold (REQ-009-40). `members.json` names two sibling artifacts of
the same run and the SHA-256 of their manifests, so the manifest of this artifact fixes both.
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
from subledger.backends.rows import LabelledRow, read_rows
from subledger.backends.threshold import decide, load_decision, write_decision
from subledger.core import (
    ErrorCode,
    SubledgerError,
    atomic_write_bytes,
    canonical_json,
    sha256_bytes,
    sha256_file,
)

__all__ = [
    "LOOKUP_CONFIDENCE",
    "LOOKUP_FIRST",
    "PAYEE_LOOKUP",
    "build_lookup_first",
    "load_lookup_first",
    "lookup_first_dev",
    "route_lookup",
]

LOOKUP_FIRST: Final = "lookup_first"  # the method and the artifact directory
PAYEE_LOOKUP: Final = "payee_lookup"
_PREDICTOR: Final = "lookup-first"
_MEMBERS_FILE: Final = "members.json"
# An answer of the lookup. Its own threshold decided, so its raw confidence is not compared with
# the model's, which is on another scale.
LOOKUP_CONFIDENCE: Final = 1.0


class _Member(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    rung: Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*$")]
    manifest_sha256: str


class _Members(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    lookup: _Member
    model: _Member


def _member(artifacts: Path, rung: str) -> _Member:
    return _Member(rung=rung, manifest_sha256=sha256_file(artifacts / rung / MANIFEST_FILE))


def lookup_first_dev(
    lookup_dir: Path,
    model_dir: Path,
    dev_path: Path,
    *,
    checked_model: ArtifactManifest | None = None,
) -> list[tuple[LabelledRow, DevPrediction, bool]]:
    """Return the ordinary joined dev predictions and whether the lookup answered."""
    lookup = verify_manifest(lookup_dir)
    model = checked_model if checked_model is not None else verify_manifest(model_dir)
    if lookup.labels != model.labels or lookup.label_field != model.label_field:
        raise SubledgerError(ErrorCode.E_VALIDATION, "The two artifacts have different labels.")
    sure_at = load_decision(lookup_dir).threshold
    answers = {p.row_id: p for p in read_dev_predictions(lookup_dir / DEV_PREDICTIONS_FILE)}
    others = {p.row_id: p for p in read_dev_predictions(model_dir / DEV_PREDICTIONS_FILE)}
    truths = read_rows(dev_path, model.label_field, model.labels)
    if not answers.keys() == others.keys() == {row.row_id for row in truths}:
        raise SubledgerError(ErrorCode.E_VALIDATION, "Dev predictions and dev rows do not match.")

    routed: list[tuple[LabelledRow, DevPrediction, bool]] = []
    for row in truths:
        answer = answers[row.row_id]
        use_lookup = decide(answer.confidence, sure_at)
        chosen = (
            DevPrediction(row.row_id, answer.label, LOOKUP_CONFIDENCE)
            if use_lookup
            else others[row.row_id]
        )
        routed.append((row, chosen, use_lookup))
    return routed


def build_lookup_first(
    artifacts: Path, model_rung: str, *, dev_path: Path, max_accepted_error: str
) -> Path:
    """Write `artifacts/lookup_first` from two finished artifacts. It trains nothing.

    The threshold is chosen on the dev rows for the pair as a whole.
    """
    lookup_dir, model_dir = artifacts / PAYEE_LOOKUP, artifacts / model_rung
    model = verify_manifest(model_dir)
    routed = lookup_first_dev(lookup_dir, model_dir, dev_path, checked_model=model)
    predictions = [chosen for _, chosen, _ in routed]
    outcomes = [(chosen.confidence, chosen.label == row.label) for row, chosen, _ in routed]

    out_dir = artifacts / LOOKUP_FIRST
    out_dir.mkdir()
    members = _Members(
        lookup=_member(artifacts, PAYEE_LOOKUP), model=_member(artifacts, model_rung)
    )
    atomic_write_bytes(out_dir / _MEMBERS_FILE, canonical_json(members.model_dump()))
    write_dev_predictions(out_dir / DEV_PREDICTIONS_FILE, predictions)
    write_decision(max_accepted_error, outcomes, out_dir)
    files = [out_dir / name for name in (DECISION_FILE, DEV_PREDICTIONS_FILE, _MEMBERS_FILE)]
    manifest = model.model_copy(
        update={
            "files": [
                ArtifactFile(path=path.name, sha256=sha256_file(path), bytes=path.stat().st_size)
                for path in files
            ],
            "method": LOOKUP_FIRST,
            "adapter_format": "json",
            "predictor": _PREDICTOR,
            "trained_on": {
                **model.trained_on,
                "dev_correct": sum(correct for _, correct in outcomes),
            },
        }
    )
    atomic_write_bytes(out_dir / MANIFEST_FILE, canonical_json(manifest.model_dump(mode="json")))
    return out_dir


def route_lookup(
    inputs: Sequence[Mapping[str, JsonValue]], lookup: Predictor, sure_at: float | None
) -> tuple[list[dict[str, JsonValue]], list[int]]:
    """Return labelled lookup answers and the positions that the base must answer."""
    outputs: list[dict[str, JsonValue]] = []
    rest: list[int] = []
    for index, output in enumerate(lookup.predict(inputs)):
        confidence = output["confidence"]
        assert isinstance(confidence, float | int)  # noqa: S101 - the Predictor contract
        if not decide(confidence, sure_at):
            rest.append(index)
        outputs.append({"label": output["label"], "confidence": LOOKUP_CONFIDENCE})
    return outputs, rest


class _LookupFirst:
    def __init__(
        self,
        manifest: ArtifactManifest,
        lookup: Predictor,
        sure_at: float | None,
        model: Predictor,
    ) -> None:
        self.manifest = manifest
        self._lookup = lookup
        self._sure_at = sure_at
        self._model = model

    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]:
        outputs, rest = route_lookup(inputs, self._lookup, self._sure_at)
        if rest:
            answers = self._model.predict([inputs[index] for index in rest])
            for index, answer in zip(rest, answers, strict=True):
                outputs[index] = answer
        return outputs


def _checked(artifacts: Path, member: _Member) -> tuple[Path, ArtifactManifest]:
    """The directory of a member and its manifest, from bytes that have the recorded hash."""
    directory = artifacts / member.rung
    return directory, read_listed_manifest(directory, member.manifest_sha256)


def load_lookup_first(artifact_dir: Path, manifest: ArtifactManifest) -> Predictor:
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
    lookup = _checked(artifact_dir.parent, members.lookup)
    model = _checked(artifact_dir.parent, members.model)
    sure = load_predictor(*lookup)  # it verifies the directory that holds the threshold
    return _LookupFirst(manifest, sure, load_decision(lookup[0]).threshold, load_predictor(*model))
