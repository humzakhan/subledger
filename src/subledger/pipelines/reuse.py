"""The step key, the record of a finished step, and the copy of its files into a new run.

A step is reused only when its key is equal and every file still matches its hash
(REQ-015-12). Nothing here carries privacy or evidence from the old run: the caller writes
both again from the current task and data (REQ-015-13).

A path is never read from a record. It follows from the current step, port and type, and the
names inside a manifest must be plain file names.

The code and library versions in a key are those this process loaded: `LOADED` is read once, as
this module is imported. When the disk no longer matches it, a later import or a training job
could run other code, so nothing is reused and no key is stored.
"""

import json
import platform
import re
import shutil
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, fields, is_dataclass
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, ValidationError

import subledger
from subledger.backends import local_cuda, local_mlx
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
from subledger.pipelines.tables import write_table
from subledger.pipelines.types import (
    CHAIN,
    MODEL,
    MODELS,
    ROWS,
    TABLE_TYPES,
    THRESHOLD,
    Block,
    ChainValue,
    ModelSet,
    ModelValue,
    Record,
    Split,
    Table,
    ThresholdValue,
    source_hash,
)

__all__ = [
    "LOADED",
    "Code",
    "Environment",
    "KeyParts",
    "Restored",
    "StepRecord",
    "code_on_disk",
    "copy_artifact",
    "digest",
    "environment",
    "find_records",
    "plain",
    "read_record",
    "restore",
    "step_key",
    "store",
    "unchanged",
    "write_record",
]

RECORD_FILE: Final = "step.json"
_NAME: Final = re.compile(r"[a-z][a-z0-9_]{0,31}")
# A library whose version can change what a step computes: the core's own, then what each GPU
# backend needs and what each of its methods records. Importing those backends loads no library.
_LIBRARIES: Final = tuple(
    dict.fromkeys(
        name.replace("_", "-")  # a module name of a backend, as its distribution is named
        for name in (
            "subledger",
            "numpy",
            "scipy",
            "scikit-learn",
            "pyarrow",
            "duckdb",
            "pydantic",
            *local_cuda.MODULES,
            *local_mlx.MODULES,
            *(
                library
                for methods in (local_cuda.METHODS, local_mlx.METHODS)
                for method in methods.values()
                for library in method.libraries
            ),
        )
    )
)


@dataclass(frozen=True, slots=True)
class Code:
    """The package, the libraries and the interpreter."""

    package: str  # every file of the installed package: the backends, blocks and core
    libraries: Mapping[str, str]
    python: str


@dataclass(frozen=True, slots=True)
class Environment:
    """What a result depends on besides the step, its inputs and the task."""

    backend: str
    backend_version: str
    code: Code  # as loaded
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
    shape_config: JsonValue  # the task's field names: what the Match blocks and jobs read
    base_model_revision: JsonValue  # each registry model the step loads: revision and precision
    libraries: JsonValue
    python: str
    accelerator: str


def step_key(parts: KeyParts) -> str:
    return sha256_bytes(canonical_json(asdict(parts)))


def _package_hash() -> str:
    """The hash of every file of the installed package."""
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


def code_on_disk() -> Code:
    libraries = {name: _installed(name) for name in _LIBRARIES}
    return Code(_package_hash(), libraries, platform.python_version())


LOADED: Final = code_on_disk()


def unchanged(blocks: Iterable[Block]) -> bool:
    """True when the disk still holds the code this process loaded, `blocks` included."""
    return code_on_disk() == LOADED and all(source_hash(block) == block.code for block in blocks)


def environment(backend: str, backend_version: str, accelerator: str) -> Environment:
    return Environment(backend, backend_version, LOADED, accelerator)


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
    rows: str | None = None  # of the JSON rows, when `hash` is of a Parquet view of them
    digest: str
    names: list[str] = []  # the artifact folders of a model or a model set


class StepRecord(_Model):
    """`steps/<step>/step.json`: written when the step is done."""

    step: str
    uses: str
    key: str | None  # None: never reused
    reused: bool
    reused_from: str | None = None  # the run the outputs were copied from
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


def store(run_dir: Path, step: str, port: str, kind: str, value: object) -> _Output:
    """Write an output that is not a model artifact, and return what the record keeps of it."""
    hashed: JsonValue = None
    rows_hash: str | None = None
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
        hashed = _write(run_dir, step, f"{port}.json", canonical_json(content))
    else:
        assert isinstance(value, Table)  # noqa: S101 - the last type a block returns
        if value.recipe != ():  # the rows of a source are the files under `inputs/`
            rows: list[JsonValue] = [
                {"row_id": r.row_id, "split": r.split, "values": dict(r.values)}
                for r in value.records
            ]
            hashed = _write(run_dir, step, f"{port}.json", canonical_json(rows))
        # A table of an apply step also has a Parquet view, if its type is one with columns here.
        if value.recipe and kind in TABLE_TYPES and _viewed(kind, value.recipe[-1].block):
            view = run_dir / "steps" / step / f"{port}.parquet"
            rows_hash, hashed = str(hashed), write_table(view, kind, value)
    return _Output(hash=hashed, rows=rows_hash, digest=digest(value), names=names)


def _viewed(kind: str, block: Block) -> bool:
    return block.package is None or kind != ROWS  # a plugin's rows have any columns


def _write(run_dir: Path, step: str, name: str, content: bytes) -> str:
    folder = run_dir / "steps" / step
    folder.mkdir(parents=True, exist_ok=True)
    atomic_write_bytes(folder / name, content)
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
    """The outputs of a finished step. Table rows have no recipe yet."""

    outputs: Mapping[str, object]
    made: tuple[Path, ...] = ()  # what the copy wrote in the new run

    def discard(self) -> None:
        """Remove exactly what the copy wrote, so that the step can run in its place."""
        _remove(self.made)


def _remove(made: Iterable[Path]) -> None:
    for path in made:
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink(missing_ok=True)


def _folder_name(name: str) -> str:
    if _NAME.fullmatch(name) is None:
        msg = "not an artifact folder name"
        raise ValueError(msg)
    return name


def copy_artifact(source: Path, target: Path) -> None:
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
        copy_artifact(source / folder, target / folder)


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
    kind: _Kind,
    port: str,
    old: _Output,
    source: tuple[Path, str],
    run_dir: Path | None,
    made: list[Path],
) -> object:
    """Check one output, after a copy into `run_dir` when there is one. `made` collects it."""
    old_dir = source[0]
    if kind in ("model", "models", "chain"):
        names = ["chain"] if kind == "chain" else [_folder_name(name) for name in old.names]
        if kind != "chain" and "chain" in names:
            msg = "a model cannot be named chain"
            raise ValueError(msg)
        hashes: dict[str, JsonValue] = {}
        models: list[ModelValue] = []
        for name in names:
            folder = old_dir / "artifacts" / name
            if run_dir is not None:
                target = run_dir / "artifacts" / name
                if target.exists():  # another step made it: it must not be replaced or removed
                    msg = "the artifact folder is in use"
                    raise ValueError(msg)
                made.append(target)
                copy_artifact(folder, target)
                folder = target
            verify_manifest(folder)
            hashes[name] = sha256_file(folder / MANIFEST_FILE)
            models.append(ModelValue(name, folder))
        if (hashes if kind == "models" else hashes[names[0]]) != old.hash:
            msg = "the artifact changed"
            raise ValueError(msg)
        if kind == "chain":
            return ChainValue(models[0].directory)
        return ModelSet(tuple(models)) if kind == "models" else models[0]
    return _restore_table(kind, port, old, source, run_dir, made)


def _restore_table(  # noqa: PLR0913, PLR0917 - as `_restore_port`, for an output kept as files
    kind: _Kind,
    port: str,
    old: _Output,
    source: tuple[Path, str],
    run_dir: Path | None,
    made: list[Path],
) -> object:
    """A table or a threshold: its JSON, and the Parquet view of a table that has one."""
    old_dir, step = source
    folder = old_dir / "steps" / step
    content = (folder / f"{port}.json").read_bytes()
    files = {f"{port}.json": content}
    if old.rows is not None:
        files[f"{port}.parquet"] = (folder / f"{port}.parquet").read_bytes()
        if sha256_bytes(files[f"{port}.parquet"]) != old.hash:
            msg = "the file changed"
            raise ValueError(msg)
    if sha256_bytes(content) != (old.hash if old.rows is None else old.rows):
        msg = "the file changed"
        raise ValueError(msg)
    if run_dir is not None:
        for name, data in files.items():
            made.append(run_dir / "steps" / step / name)
            _write(run_dir, step, name, data)
    if kind == "threshold":
        found = _Threshold.model_validate_json(content)
        return ThresholdValue(found.decision, found.dev_correct)
    rows = [_Row.model_validate(row) for row in json.loads(content)]
    return Table(tuple(Record(r.row_id, r.split, r.values, None) for r in rows))


def restore(
    old_dir: Path, record: StepRecord, block: Block, run_dir: Path | None
) -> Restored | None:
    """The checked outputs of a finished step, copied into `run_dir`. None: run the step.

    With `run_dir` None the files are checked where they are and nothing is written.
    """
    made: list[Path] = []
    outputs: dict[str, object] = {}
    complete = False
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
        complete = True
    except (OSError, ValueError, SubledgerError):  # ValidationError is a ValueError
        return None
    finally:
        if not complete:
            _remove(made)
    return Restored(outputs, tuple(made))
