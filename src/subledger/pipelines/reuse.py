"""The step key, the record of a finished step, and the copy of its files into a new run.

A step is reused only when its key is equal and every file still matches its hash
(REQ-015-12). Nothing here carries privacy or evidence from the old run: the caller writes
both again from the current task and data (REQ-015-13).

A path is never read from a record. It follows from the current step, port and type, and the
names inside a manifest must be plain file names.
"""

import inspect
import json
import re
import shutil
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, fields, is_dataclass
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, ValidationError

import subledger
from subledger.backends.base import (
    MANIFEST_FILE,
    MEMBERS_DIR,
    ArtifactManifest,
    verify_manifest,
)
from subledger.backends.threshold import Decision
from subledger.core.errors import SubledgerError
from subledger.core.fsio import atomic_write_bytes
from subledger.core.ids import canonical_json, sha256_bytes, sha256_file
from subledger.core.types import JsonValue
from subledger.pipelines.types import (
    CHAIN,
    MODEL,
    MODELS,
    THRESHOLD,
    Block,
    ChainValue,
    ModelSet,
    ModelValue,
    Record,
    Split,
    Table,
    ThresholdValue,
)

__all__ = [
    "Environment",
    "KeyParts",
    "Restored",
    "StepRecord",
    "code_hash",
    "digest",
    "environment",
    "find_records",
    "plain",
    "read_record",
    "restore",
    "step_key",
    "store",
    "write_record",
]

RECORD_FILE: Final = "step.json"
_NAME: Final = re.compile(r"[a-z][a-z0-9_]{0,31}")
# A library whose version can change what a step computes.
_LIBRARIES: Final = (
    "subledger",
    "numpy",
    "scipy",
    "scikit-learn",
    "pyarrow",
    "duckdb",
    "pydantic",
    "torch",
    "transformers",
    "peft",
    "safetensors",
    "mlx",
    "mlx-lm",
)


@dataclass(frozen=True, slots=True)
class Environment:
    """What a result depends on besides the step, its inputs and the task."""

    backend: str
    backend_version: str
    backend_code: str
    libraries: Mapping[str, str]
    accelerator: str


@dataclass(frozen=True, slots=True)
class KeyParts:
    """Everything the step key is the hash of. A field added here is part of the key."""

    block: str
    version: int
    block_code: str
    backend: str
    backend_version: str
    backend_code: str
    config: JsonValue
    inputs: JsonValue  # for each port: the key that made the value, and the value as received
    context: JsonValue  # step name, seed, labels, error limit, dataset
    files: JsonValue  # the hashes of the run's train and dev files, which a job reads
    task_params: JsonValue
    base_model_revision: str | None
    libraries: JsonValue
    accelerator: str


def step_key(parts: KeyParts) -> str:
    return sha256_bytes(canonical_json(asdict(parts)))


def _package_hash() -> str:
    """The hash of every file of the installed package: the backends, blocks and core."""
    root = Path(subledger.__file__).resolve().parent
    files = sorted(
        (path.relative_to(root).as_posix(), path)
        for path in root.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    )
    return sha256_bytes(canonical_json([[name, sha256_file(path)] for name, path in files]))


def _installed(name: str) -> str:
    try:
        return version(name)
    except PackageNotFoundError:
        return "absent"


def environment(backend: str, backend_version: str, accelerator: str) -> Environment:
    libraries = {name: _installed(name) for name in _LIBRARIES}
    return Environment(backend, backend_version, _package_hash(), libraries, accelerator)


def code_hash(block: Block) -> str:
    """The hash of the file that defines the function of the block."""
    function = block.apply if block.run is None else block.run
    assert function is not None  # noqa: S101 - a block has `run` or `apply`
    source = inspect.getsourcefile(function)
    assert source is not None  # noqa: S101 - a block is written in a file
    return sha256_file(Path(source))


def plain(value: object) -> JsonValue:  # noqa: PLR0911 - one branch for each kind of value
    """A value that flows between steps as JSON, with each artifact as its manifest hash."""
    if value is None or isinstance(value, bool | int | float | str):
        return value
    if isinstance(value, ModelValue):
        return {"name": value.name, "manifest": sha256_file(value.directory / MANIFEST_FILE)}
    if isinstance(value, ChainValue):
        return {"chain": sha256_file(value.directory / MANIFEST_FILE)}
    if isinstance(value, Block):
        return f"{value.descriptor.name}@{value.descriptor.version}"
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, Mapping):
        return {str(k): plain(v) for k, v in value.items()}  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType] - any mapping
    if isinstance(value, list | tuple):
        return [plain(item) for item in value]  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType] - any sequence
    if is_dataclass(value) and not isinstance(value, type):
        return {item.name: plain(getattr(value, item.name)) for item in fields(value)}
    msg = f"a {type(value).__name__} cannot be part of a step key"
    raise TypeError(msg)


def digest(value: object) -> str:
    """The hash of a value. For a table: its rows, the steps that rebuild it and their models."""
    return sha256_bytes(canonical_json(plain(value)))


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class _Output(_Model):
    hash: JsonValue  # as in the lock file
    digest: str
    names: list[str] = []  # the artifact folders of a model or a model set


class StepRecord(_Model):
    """`steps/<step>/step.json`: written when the step is done."""

    step: str
    uses: str
    key: str | None  # None: never reused
    reused: bool
    privacy_class: str
    evidence: str
    outputs: dict[str, _Output]


class _Row(_Model):
    row_id: str
    split: Split
    values: dict[str, JsonValue]


class _Threshold(_Model):
    decision: Decision
    dev_correct: int


def store(run_dir: Path, step: str, port: str, value: object) -> _Output:
    """Write an output that is not a model artifact, and return what the record keeps of it."""
    hashed: JsonValue = None
    names: list[str] = []
    if isinstance(value, ModelValue):
        names = [value.name]
        hashed = sha256_file(value.directory / MANIFEST_FILE)
    elif isinstance(value, ModelSet):
        names = [model.name for model in value.models]
        hashed = {m.name: sha256_file(m.directory / MANIFEST_FILE) for m in value.models}
    elif isinstance(value, ChainValue):
        verify_manifest(value.directory)
        hashed = sha256_file(value.directory / MANIFEST_FILE)
    elif isinstance(value, ThresholdValue):
        content: JsonValue = {
            "decision": value.decision.model_dump(mode="json"),
            "dev_correct": value.dev_correct,
        }
        hashed = _write(run_dir, step, port, canonical_json(content))
    else:
        assert isinstance(value, Table)  # noqa: S101 - the last type a block returns
        if value.recipe != ():  # the rows of a source are the files under `inputs/`
            rows: list[JsonValue] = [
                {"row_id": r.row_id, "split": r.split, "values": dict(r.values)}
                for r in value.records
            ]
            hashed = _write(run_dir, step, port, canonical_json(rows))
    return _Output(hash=hashed, digest=digest(value), names=names)


def _write(run_dir: Path, step: str, port: str, content: bytes) -> str:
    folder = run_dir / "steps" / step
    folder.mkdir(parents=True, exist_ok=True)
    atomic_write_bytes(folder / f"{port}.json", content)
    return sha256_bytes(content)


def write_record(run_dir: Path, record: StepRecord) -> None:
    folder = run_dir / "steps" / record.step
    folder.mkdir(parents=True, exist_ok=True)
    atomic_write_bytes(folder / RECORD_FILE, canonical_json(record.model_dump(mode="json")))


def read_record(run_dir: Path, step: str) -> StepRecord | None:
    """None when the step did not finish, or its record cannot be read."""
    try:
        data = (run_dir / "steps" / step / RECORD_FILE).read_bytes()
        return StepRecord.model_validate_json(data)
    except (OSError, ValidationError):
        return None


def find_records(runs: Sequence[Path], step: str, key: str) -> list[tuple[Path, StepRecord]]:
    """The finished steps of earlier runs with this key, in the order of `runs`."""
    found = ((run_dir, read_record(run_dir, step)) for run_dir in runs)
    return [(run_dir, r) for run_dir, r in found if r is not None and r.key == key]


@dataclass(frozen=True, slots=True)
class Restored:
    """The outputs of a finished step, now in the new run. Table rows have no recipe yet."""

    outputs: Mapping[str, object]


def _folder_name(name: str) -> str:
    if _NAME.fullmatch(name) is None:
        msg = "not an artifact folder name"
        raise ValueError(msg)
    return name


def _copy_artifact(source: Path, target: Path) -> None:
    """Copy what the manifest lists, and no other file."""
    manifest = ArtifactManifest.model_validate_json((source / MANIFEST_FILE).read_bytes())
    target.mkdir(parents=True)
    for name in [*(entry.path for entry in manifest.files), MANIFEST_FILE]:
        if name != Path(name).name or name in ("", ".", "..") or (source / name).is_symlink():
            msg = "not a plain file of the artifact"
            raise ValueError(msg)
        shutil.copyfile(source / name, target / name)
    for member in manifest.members:
        folder = Path(MEMBERS_DIR) / _folder_name(member.name)
        _copy_artifact(source / folder, target / folder)


type _Kind = Literal["model", "models", "chain", "threshold", "table"]


def _kind(port_type: str) -> _Kind:
    kinds: Mapping[str, _Kind] = {
        MODEL: "model",
        MODELS: "models",
        CHAIN: "chain",
        THRESHOLD: "threshold",
    }
    return kinds.get(port_type, "table")


def _restore_port(  # noqa: PLR0913, PLR0917 - one output, where it was and where it goes
    kind: _Kind, port: str, old: _Output, source: tuple[Path, str], run_dir: Path, made: list[Path]
) -> object:
    """Copy one output and check it. `made` collects what to remove if a check fails."""
    old_dir, step = source
    if kind in ("model", "models", "chain"):
        names = ["chain"] if kind == "chain" else [_folder_name(name) for name in old.names]
        if kind != "chain" and "chain" in names:
            msg = "a model cannot be named chain"
            raise ValueError(msg)
        hashes: dict[str, JsonValue] = {}
        models: list[ModelValue] = []
        for name in names:
            target = run_dir / "artifacts" / name
            if target.exists():  # another step made it: it must not be replaced or removed
                msg = "the artifact folder is in use"
                raise ValueError(msg)
            made.append(target)
            _copy_artifact(old_dir / "artifacts" / name, target)
            verify_manifest(target)
            hashes[name] = sha256_file(target / MANIFEST_FILE)
            models.append(ModelValue(name, target))
        if (hashes if kind == "models" else hashes[names[0]]) != old.hash:
            msg = "the artifact changed"
            raise ValueError(msg)
        if kind == "chain":
            return ChainValue(run_dir / "artifacts" / "chain")
        return ModelSet(tuple(models)) if kind == "models" else models[0]
    content = (old_dir / "steps" / step / f"{port}.json").read_bytes()
    if sha256_bytes(content) != old.hash:
        msg = "the file changed"
        raise ValueError(msg)
    made.append(run_dir / "steps" / step / f"{port}.json")
    _write(run_dir, step, port, content)
    if kind == "threshold":
        found = _Threshold.model_validate_json(content)
        return ThresholdValue(found.decision, found.dev_correct)
    rows = [_Row.model_validate(row) for row in json.loads(content)]
    return Table(tuple(Record(r.row_id, r.split, r.values, None) for r in rows))


def restore(old_dir: Path, record: StepRecord, block: Block, run_dir: Path) -> Restored | None:
    """Copy the outputs into `run_dir` after their file hashes are checked. None: run the step."""
    made: list[Path] = []
    outputs: dict[str, object] = {}
    try:
        if set(record.outputs) != set(block.descriptor.outputs):
            return None
        for port, port_type in block.descriptor.outputs.items():
            kind = _kind(port_type)
            if kind == "table" and block.descriptor.phase != "apply":
                return None  # only an apply step can rebuild how its table was made
            source = (old_dir, record.step)
            old = record.outputs[port]
            outputs[port] = _restore_port(kind, port, old, source, run_dir, made)
    except (OSError, ValueError, SubledgerError):  # ValidationError is a ValueError
        for path in made:
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink(missing_ok=True)
        return None
    return Restored(outputs)
