"""Backend types, the Backend and Predictor protocols and artifact verification (SPEC-009 1.1)."""

import json
import time
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Final, Literal, Protocol, Self, runtime_checkable

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictInt,
    StrictStr,
    ValidationError,
    model_validator,
)

from subledger.core import (
    ErrorCode,
    JsonValue,
    PrivacyClass,
    SubledgerError,
    content_id,
    sha256_bytes,
    sha256_file,
)

__all__ = [
    "DECISION_FILE",
    "MANIFEST_FILE",
    "MAX_PARAMS",
    "MEMBERS_DIR",
    "TERMINAL_STATES",
    "ArtifactFile",
    "ArtifactManifest",
    "ArtifactMember",
    "BackendProtocol",
    "Capabilities",
    "CostEstimate",
    "JobHandle",
    "JobSpec",
    "JobStatus",
    "LogChunk",
    "Predictor",
    "UpstreamRun",
    "job_spec_id",
    "resolve_output_dir",
    "sibling_artifacts",
    "verify_manifest",
    "wait_for_job",
]

MAX_PARAMS: Final = 9_000_000_000
MANIFEST_FILE: Final = "manifest.json"
DECISION_FILE: Final = "decision.json"
MEMBERS_DIR: Final = "members"  # the member artifacts of a chain (ADR-028)
# The joined predictors. Their artifacts name sibling artifacts of the same run in `members.json`.
_JOINED: Final = frozenset({"blend", "lookup-first"})
_SIBLINGS_FILE: Final = "members.json"
TERMINAL_STATES: Final = frozenset({"succeeded", "failed", "cancelled"})


class _Frozen(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Capabilities(_Frozen):
    name: str
    version: str
    data_leaves_machine: bool  # required, no default (REQ-009-01)
    requires_network: bool
    methods: list[str]
    hardware: list[Literal["cpu", "mlx", "cuda"]]
    max_params: int = Field(le=MAX_PARAMS)
    supports_cancel: bool
    supports_logs: bool
    supports_vendor_cap: bool = False
    ready: bool
    not_ready_reason: str | None

    @model_validator(mode="after")
    def _reason_when_not_ready(self) -> Self:
        if not self.ready and not self.not_ready_reason:
            msg = "not_ready_reason is required when ready is false"
            raise ValueError(msg)
        return self


class JobSpec(_Frozen):
    """One training job. Every path is relative to the project root (D11)."""

    schema_version: Literal[1]
    run_id: str
    task: str
    task_version: int
    task_spec_hash: str
    privacy_class: PrivacyClass
    backend: str
    base_model: str
    method: str
    params: dict[str, StrictBool | StrictInt | StrictStr]
    dataset_hash: str
    train_path: str
    dev_path: str
    train_sha256: str
    dev_sha256: str
    output_dir: str
    seed: int
    budget_cap_micro_usd: int = Field(ge=0, strict=True)


class CostEstimate(_Frozen):
    quote_micro_usd: int
    confidence: Literal["exact", "vendor_quote", "heuristic"]
    basis: str


class JobHandle(_Frozen):
    backend: str
    handle_id: str


class JobStatus(_Frozen):
    state: Literal["queued", "running", "succeeded", "failed", "cancelled"]
    progress: tuple[int, int | None] | None
    cost_micro_usd: int | None
    message: str | None


class LogChunk(_Frozen):
    lines: list[str]
    next_offset: int


class ArtifactFile(_Frozen):
    path: str  # file name inside the artifact directory
    sha256: str
    bytes: int


class UpstreamRun(_Frozen):
    """The run of another task that a member was copied from (SPEC-007 section 1.2b)."""

    task: str = Field(pattern=r"^[a-z][a-z0-9-]{1,62}$")
    run_id: str = Field(pattern=r"^run_[0-9a-f]{16}$")


class ArtifactMember(_Frozen):
    name: str  # the folder under `members/`
    manifest_sha256: str
    upstream: UpstreamRun | None = None


class ArtifactManifest(_Frozen):
    format_version: Literal[1]
    files: list[ArtifactFile]  # every file except manifest.json itself
    base_model: str
    method: str
    adapter_format: Literal["safetensors", "json"]
    predictor: str
    label_field: str
    labels: list[str]
    trained_on: dict[str, int | str]  # dataset_hash, n_train, n_dev, dev_correct
    library_versions: dict[str, str] = {}  # name to version, written at training time
    gpu_name: str | None = None  # None for a job that used no GPU
    driver_version: str | None = None
    seeds: dict[str, StrictInt] = {}
    members: list[ArtifactMember] = []
    output_kind: Literal["label", "links"] = "label"


@runtime_checkable
class BackendProtocol(Protocol):
    def capabilities(self) -> Capabilities: ...

    def estimate(self, job: JobSpec) -> CostEstimate: ...

    def submit(self, job: JobSpec) -> JobHandle: ...

    def status(self, handle: JobHandle) -> JobStatus: ...

    def logs(self, handle: JobHandle, offset: int = 0) -> LogChunk: ...

    def cancel(self, handle: JobHandle) -> None: ...

    def fetch_artifacts(self, handle: JobHandle, dest: Path) -> ArtifactManifest: ...


class Predictor(Protocol):
    """A loaded artifact. Each output holds `label` (str) and `confidence` (float, 0 to 1)."""

    manifest: ArtifactManifest

    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]: ...


def job_spec_id(spec: JobSpec) -> str:
    """Return `content_id("js", spec dump)`."""
    return content_id("js", spec.model_dump(mode="json"))


def resolve_output_dir(project_root: Path, output_dir: str) -> Path:
    """Return `output_dir` under the project root. Raise `E_VALIDATION` when it leads outside."""
    root = project_root.resolve()
    target = (root / output_dir).resolve()
    if not target.is_relative_to(root):
        raise SubledgerError(ErrorCode.E_VALIDATION, "The output directory is outside the project.")
    return target


def wait_for_job(
    backend: BackendProtocol, handle: JobHandle, *, timeout_s: float, poll_s: float = 0.5
) -> JobStatus:
    """Poll `status` until the job ends: the interim wait until the job runner replaces it.

    After `timeout_s` it tries `cancel` and raises `E_JOB_TIMEOUT`. Any other error, or an
    interrupt, also tries `cancel` and then propagates. A failing `cancel` never replaces it.
    """
    deadline = time.monotonic() + timeout_s
    try:
        while (status := backend.status(handle)).state not in TERMINAL_STATES:
            if time.monotonic() >= deadline:
                raise SubledgerError(
                    ErrorCode.E_JOB_TIMEOUT,
                    "The job did not finish in time.",
                    "It was told to stop. Run it again.",
                )
            time.sleep(poll_s)
    except BaseException as first:
        try:
            backend.cancel(handle)
        except Exception as err:  # noqa: BLE001 - SPEC-009 1.1: the first error is the one raised
            first.add_note(f"cancel also failed: {type(err).__name__}")
        raise
    return status


def _mismatch() -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, "artifact_hash_mismatch")


def verify_manifest(artifact_dir: Path) -> ArtifactManifest:
    """Recompute every sha256, of the members and the named sibling artifacts too.

    Raise `E_VALIDATION` `artifact_hash_mismatch` on any difference.
    """
    try:
        manifest = ArtifactManifest.model_validate_json((artifact_dir / MANIFEST_FILE).read_bytes())
    except (OSError, ValidationError) as err:
        raise _mismatch() from err
    for entry in manifest.files:
        # A listed path is a plain file name, so a manifest cannot point outside its directory.
        if entry.path != Path(entry.path).name or entry.path in ("", ".", ".."):
            raise _mismatch()
        target = artifact_dir / entry.path
        if target.is_symlink() or not target.is_file():
            raise _mismatch()
        if target.stat().st_size != entry.bytes or sha256_file(target) != entry.sha256:
            raise _mismatch()
    _verify_members(artifact_dir / MEMBERS_DIR, manifest.members)
    for sibling, _ in sibling_artifacts(artifact_dir, manifest):
        verify_manifest(sibling)  # no cycle: each manifest fixes the hashes of those it names
    return manifest


class _Sibling(_Frozen):
    rung: str = Field(pattern=r"^[a-z][a-z0-9_]*$")  # one plain folder name
    manifest_sha256: str


def sibling_artifacts(artifact_dir: Path, manifest: ArtifactManifest) -> list[tuple[Path, str]]:
    """The sibling artifacts that a `lookup_first` or a `blend` artifact answers with.

    Each comes with the manifest hash that `members.json` lists for it. `members.json` is read
    once and must hold the bytes that `manifest` lists. Empty for every other artifact. Raise
    `artifact_hash_mismatch` when a named one is missing or changed.
    """
    listed = {entry.path: entry.sha256 for entry in manifest.files}
    if manifest.predictor not in _JOINED or _SIBLINGS_FILE not in listed:
        return []  # without the file, the loader of a joined predictor refuses
    try:
        content = (artifact_dir / _SIBLINGS_FILE).read_bytes()
        if sha256_bytes(content) != listed[_SIBLINGS_FILE]:
            raise _mismatch()
        document = json.loads(content)
        named = [_Sibling.model_validate(v) for v in document.values() if isinstance(v, dict)]
    except (OSError, ValueError, AttributeError) as err:
        raise _mismatch() from err
    found: list[tuple[Path, str]] = []
    for sibling in named:
        directory = artifact_dir.parent / sibling.rung
        file = directory / MANIFEST_FILE
        if not _is_folder(directory) or not file.is_file():
            raise _mismatch()
        if sha256_file(file) != sibling.manifest_sha256:
            raise _mismatch()
        found.append((directory, sibling.manifest_sha256))
    return found


def _is_folder(path: Path) -> bool:
    """A real directory: no link or junction can lead out of the artifact."""
    return path.is_dir() and not path.is_symlink() and not path.is_junction()


def _verify_members(folder: Path, members: list[ArtifactMember]) -> None:
    """Refuse a changed, missing or unlisted member."""
    names = sorted(member.name for member in members)
    if not names and not folder.exists():
        return
    if not _is_folder(folder) or sorted(path.name for path in folder.iterdir()) != names:
        raise _mismatch()
    for member in members:  # the names equal those on disk, each once: none leads elsewhere
        directory = folder / member.name
        manifest = directory / MANIFEST_FILE
        if not _is_folder(directory) or not manifest.is_file():
            raise _mismatch()
        if sha256_file(manifest) != member.manifest_sha256:
            raise _mismatch()
        verify_manifest(directory)
