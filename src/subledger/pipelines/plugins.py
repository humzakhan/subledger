"""Blocks from installed packages, through the entry-point group `subledger.blocks`.

The entry name is `name@version` and the value is a `Block` (SPEC-015 section 1.9). A plugin that
does not load, takes a built-in name or prefix, or shares its name with another is not
registered. Nor is one that declares a type with other columns than a plugin before it in name
order. No other block is affected.

The core builds its own `Block` from what the package gave: it sets `source`, and it wraps each
function, so that no message of a plugin, which may hold row text, reaches a caller.

A plugin is code that the owner installed. These rules find mistakes. They do not contain
hostile code, which needs tier T2 (ADR-017).
"""

import inspect
import re
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from copy import deepcopy
from dataclasses import dataclass, replace
from importlib.metadata import Distribution, EntryPoint
from pathlib import Path
from typing import Final, cast

from pydantic import BaseModel

from subledger.backends.base import Predictor
from subledger.backends.installed import installed
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.ids import canonical_json, sha256_bytes, sha256_file
from subledger.core.types import JsonValue
from subledger.pipelines.conformance import block_faults, output_fault, run_fault
from subledger.pipelines.types import (
    ApplyFunction,
    Block,
    BlockContext,
    BlockDescriptor,
    Port,
    RunFunction,
    Table,
)

__all__ = ["GROUP", "Skipped", "load_plugins"]

GROUP: Final = "subledger.blocks"
_ENTRY: Final = re.compile(r"([a-z][a-z0-9_]*)(?:\.[a-z][a-z0-9_]*)+@[1-9][0-9]{0,8}")
_SHOWN: Final = re.compile(r"[A-Za-z0-9_.@-]{1,80}")

# What each distribution held when this process first loaded a block of it.
_LOADED: dict[tuple[str, str], tuple[str, frozenset[Path]]] = {}


@dataclass(frozen=True, slots=True)
class Skipped:
    entry: str  # the entry name, or `*` when it is not a plain name
    reason: str  # fixed words


def _snapshot(dist: Distribution) -> tuple[str, frozenset[Path]]:
    """The hash of every file of the installed package, and those files. ("", empty) when they
    cannot be listed.

    The files are those the package lists, and every file now in its top folders, so that a file
    added later counts too.
    """
    try:
        listed = dist.files
        if listed is None:
            return "", frozenset()
        root = Path(str(dist.locate_file(""))).resolve()
        found: set[Path] = set()
        tops: set[Path] = set()
        for item in listed:
            found.add(Path(str(dist.locate_file(item))).resolve())
            top = item.parts[0]
            if (
                len(item.parts) > 1
                and top != ".."
                and not top.endswith((".dist-info", ".egg-info"))
            ):
                tops.add(root / top)
        for top in tops:
            found.update(path.resolve() for path in top.rglob("*") if path.is_file())
        files = frozenset(
            path for path in found if "__pycache__" not in path.parts and path.suffix != ".pyc"
        )
        hashes = sorted(
            [path.relative_to(root, walk_up=True).as_posix(), sha256_file(path)]
            if path.is_file()
            else [path.relative_to(root, walk_up=True).as_posix(), ""]
            for path in files
        )
        return sha256_bytes(canonical_json(cast("JsonValue", hashes))), files
    except Exception:  # noqa: BLE001 - the list of files in a damaged package raises anything
        return "", frozenset()


@dataclass(frozen=True, slots=True, eq=False)
class _Installed:
    """The package of one plugin block."""

    name: str
    version: str
    dist: Distribution
    modules: frozenset[Path]  # the files of the entry module and of the functions of the block
    loaded: str  # the code hash as loaded; "" when the files cannot be listed

    def current(self) -> str:
        """The code hash of the files on disk now."""
        found, files = _snapshot(self.dist)
        return found if self.modules <= files else ""


def _sources(functions: Iterable[Callable[..., object] | None]) -> frozenset[Path]:
    """The file of each function; a path that no package holds when a file cannot be told."""
    found: set[Path] = set()
    for function in functions:
        if function is None:
            continue
        try:
            source = inspect.getsourcefile(inspect.unwrap(function))
        except TypeError:
            source = None
        found.add(Path(source).resolve() if source else Path())
    return frozenset(found)


def _failed(uses: str, error: BaseException) -> SubledgerError:
    """A new error with a fixed message: the old one may hold row text."""
    code = error.code if isinstance(error, SubledgerError) else ErrorCode.E_VALIDATION
    return SubledgerError(
        code,
        f"The plugin block {uses} failed.",
        "Fix or remove the installed package that adds this block.",
    )


def _guarded[**P, R](uses: str, function: Callable[P, R]) -> Callable[P, R]:
    def call(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return function(*args, **kwargs)
        except (Exception, SystemExit) as err:  # noqa: BLE001 - its message may hold row text
            raise _failed(uses, err) from None

    return call


def _own(value: object) -> object:
    """A table with values of its own: a plugin cannot change what another step reads."""
    if not isinstance(value, Table):
        return value
    records = tuple(replace(r, values=deepcopy(dict(r.values))) for r in value.records)
    return replace(value, records=records)


def _guarded_run(uses: str, raw: Block, checked: Callable[[], Block]) -> RunFunction:
    function = raw.run
    assert function is not None  # noqa: S101 - the caller has a block with `run`

    def run(
        context: BlockContext, config: BaseModel, inputs: Mapping[str, object]
    ) -> dict[str, object]:
        given = {port: _own(value) for port, value in inputs.items()}
        outputs = function(context, config, given)
        root = context.out_dir.parents[1]  # the folder of the run
        if run_fault(checked(), root, outputs):
            msg = "the outputs do not fit the ports"
            raise ValueError(msg)
        # A table of a `run` step cannot be built again from a new input, so no chain serves it.
        return {
            port: replace(value, recipe=None, members={}) if isinstance(value, Table) else value
            for port, value in outputs.items()
        }

    return _guarded(uses, run)


def _guarded_apply(uses: str, raw: Block, checked: Callable[[], Block]) -> ApplyFunction:
    function = raw.apply
    assert function is not None  # noqa: S101 - the caller has an apply block

    def apply(
        config: BaseModel,
        models: Mapping[str, Predictor],
        table: Sequence[Mapping[str, JsonValue]],
    ) -> list[dict[str, JsonValue]]:
        # a copy: a plugin cannot change the table that another step reads
        outputs = function(config, models, deepcopy(list(table)))
        if output_fault(checked(), len(table), outputs):
            msg = "the output does not fit its type"
            raise ValueError(msg)
        return outputs

    return _guarded(uses, apply)


def _core_block(raw: object, uses: str, package: _Installed) -> Block:
    """The core's own block for what the entry point gave. It raises for anything else."""
    if type(raw) is not Block:
        msg = "not a Block"
        raise TypeError(msg)
    given = raw.descriptor
    values = {name: getattr(given, name) for name in BlockDescriptor.model_fields}
    values["inputs"] = {
        name: Port.model_validate(port.model_dump()) for name, port in given.inputs.items()
    }
    values["source"] = "plugin"  # from where the block was found, never from what it says
    descriptor = BlockDescriptor.model_validate(values)
    descriptor.config_model.model_json_schema()  # `block show` needs it
    built: list[Block] = []
    block = Block(
        descriptor,
        run=None if raw.run is None else _guarded_run(uses, raw, lambda: built[0]),
        apply=None if raw.apply is None else _guarded_apply(uses, raw, lambda: built[0]),
        bind=None if raw.bind is None else _guarded(uses, raw.bind),
        bound_model=raw.bound_model,
        loads=tuple(raw.loads),
        package=package,
    )
    built.append(block)
    return block


def _refusal(block: Block, uses: str) -> str | None:
    """Why a block that loaded may not be registered, else None."""
    found = block.descriptor
    if f"{found.name}@{found.version}" != uses:
        return "its name and version differ from the entry name"
    return next((words for _check, words in block_faults(block)), None)


def _key(dist: Distribution) -> tuple[str, str]:
    return str(dist.locate_file("")), str(dist.metadata["Name"])


def _import(points: Iterable[EntryPoint]) -> dict[str, tuple[object, Path]]:
    """What each entry point gives and the file of its module, by entry name, for those that load.

    The hash of a distribution is settled here, after all its entries were tried, and is kept for
    the process: its blocks must not get one hash first and another later.
    """
    found: dict[str, tuple[object, Path]] = {}
    pending: dict[tuple[str, str], tuple[str, frozenset[Path]]] = {}
    failed: set[tuple[str, str]] = set()
    try:
        for point in points:
            dist = point.dist
            assert dist is not None  # noqa: S101 - an entry point that was found has one
            try:
                key = _key(dist)
            except Exception:  # noqa: BLE001, S112 - without a name it is skipped as not loaded
                continue
            if key not in _LOADED and key not in pending:
                pending[key] = _snapshot(dist)  # before the import: what the process loads
            try:
                raw = cast("object", point.load())
                module = __import__(point.module, fromlist=["__file__"]).__file__
                found[point.name] = raw, Path(str(module)).resolve()
            except BaseException as err:
                failed.add(key)
                if not isinstance(err, Exception | SystemExit):
                    raise
    finally:
        for key, snapshot in pending.items():
            # Parts of a package that did not load may stay imported: no hash says what runs.
            _LOADED[key] = ("", frozenset()) if key in failed else snapshot
    return found


def _load(point: EntryPoint, raw: object, module: Path) -> Block:
    dist = point.dist
    assert dist is not None  # noqa: S101 - an entry point that was found has one
    loaded, files = _LOADED[_key(dist)]
    functions = (raw.run, raw.apply, raw.bind) if type(raw) is Block else ()
    modules = _sources(functions) | {module}
    name, version = str(dist.metadata["Name"]), str(dist.version)
    package = _Installed(name, version, dist, modules, loaded if modules <= files else "")
    return _core_block(raw, point.name, package)


def _conflicts(block: Block, registered: Iterable[Block]) -> bool:
    """True when a type of `block` has other columns in a plugin that is already registered."""
    return any(
        set(other.descriptor.types.get(kind, columns)) != set(columns)
        for other in registered
        for kind, columns in block.descriptor.types.items()
    )


def _name_refusal(
    uses: str, count: int, builtin: Mapping[str, Block], reserved: set[str]
) -> str | None:
    """Why an entry is not even imported, else None."""
    match = _ENTRY.fullmatch(uses)
    if count > 1:
        return "two packages give this name and version"
    if uses in builtin or (match is not None and match[1] in reserved):
        return "it takes a built-in name or prefix"
    return "the entry name is not name@version" if match is None else None


def load_plugins(builtin: Mapping[str, Block]) -> tuple[dict[str, Block], list[Skipped]]:
    """The installed blocks that may be registered, by `name@version`, and those left out."""
    points, unread = installed(GROUP)
    counts = Counter(point.name for point in points)
    reserved = {block.descriptor.name.split(".")[0] for block in builtin.values()}
    blocks: dict[str, Block] = {}
    skipped: list[Skipped] = []
    if unread:
        skipped.append(Skipped("*", "a package has a file of entry points that cannot be read"))
    refused = {
        uses: words
        for uses, count in counts.items()
        if (words := _name_refusal(uses, count, builtin, reserved)) is not None
    }
    wanted = {point.name: point for point in points if point.name not in refused}
    imported = _import(wanted[uses] for uses in sorted(wanted))
    for uses in sorted(counts):
        reason = refused.get(uses)
        if reason is None and uses not in imported:
            reason = "it does not load"
        elif reason is None:
            try:
                block = _load(wanted[uses], *imported[uses])
                reason = _refusal(block, uses)
                if reason is None and _conflicts(block, blocks.values()):
                    reason = "it declares a type differently from another plugin"
            except (Exception, SystemExit):  # noqa: BLE001 - a faulty plugin stops no other
                reason = "it does not load"
            else:
                if reason is None:
                    blocks[uses] = block
        if reason is not None:
            skipped.append(Skipped(uses if _SHOWN.fullmatch(uses) else "*", reason))
    return blocks, skipped
