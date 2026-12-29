"""The block contract and the values that flow between steps (SPEC-015 section 1.2)."""

import inspect
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field

from subledger.backends.base import Predictor, UpstreamRun
from subledger.backends.threshold import Decision
from subledger.core.ids import sha256_file
from subledger.core.types import JsonValue
from subledger.shapes.enums import Shape

__all__ = [
    "BUILTIN_TYPES",
    "CHAIN",
    "COMPARATORS",
    "LABELLED_ROWS",
    "LINKS",
    "MATCH_COMPARATORS",
    "MODEL",
    "MODELS",
    "PAIRS",
    "PREDICTIONS",
    "ROWS",
    "SCORES",
    "TABLE_TYPES",
    "THRESHOLD",
    "Block",
    "BlockContext",
    "BlockDescriptor",
    "ChainStep",
    "ChainValue",
    "ModelSet",
    "ModelValue",
    "NoConfig",
    "Package",
    "PairRow",
    "PairRows",
    "Port",
    "Record",
    "Split",
    "Table",
    "ThresholdValue",
    "expect",
    "is_table",
    "source_hash",
]

ROWS: Final = "rows@1"
PREDICTIONS: Final = "predictions@1"
MODEL: Final = "model@1"
MODELS: Final = "models@1"
THRESHOLD: Final = "threshold@1"
CHAIN: Final = "chain@1"
# Match (SPEC-015 section 1.7). A table holds one record for each case.
PAIRS: Final = "pairs@1"
SCORES: Final = "scores@1"
LINKS: Final = "links@1"
# cases whose records hold the label another model gave them (SPEC-015 section 1.10)
LABELLED_ROWS: Final = "labelled_rows@1"
# the types the core can cut by split
TABLE_TYPES: Final = frozenset({ROWS, PREDICTIONS, PAIRS, SCORES, LINKS, LABELLED_ROWS})
BUILTIN_TYPES: Final = TABLE_TYPES | {MODEL, MODELS, THRESHOLD, CHAIN}
# The comparators of a Classify chain. The scorer loads each from `artifacts/<name>`.
COMPARATORS: Final = ("majority", "keyword_rules", "payee_lookup")
MATCH_COMPARATORS: Final = ("no_link", "exact_rule")

type Split = Literal["train", "dev"]
type Use = Literal["fit", "tune", "apply"]


class Port(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    accepts: list[str]
    use: Use  # train rows, dev rows, or both without labels
    required: bool = True


class NoConfig(BaseModel):
    """The config of a block that takes no setting."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class BlockDescriptor(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    version: int
    summary: str
    shapes: list[Shape]
    inputs: dict[str, Port]
    outputs: dict[str, str]  # port name to type
    config_model: type[BaseModel]  # extra="forbid"
    phase: Literal["source", "fit", "apply", "freeze"]
    runs_as: Literal["inline", "job"]
    determinism: Literal["exact", "seeded"]
    whole_batch: bool
    source: Literal["builtin", "plugin"]
    data_leaves_machine: bool = False  # of a plugin block: rule V9 applies to it
    # The types a plugin declares, each with its columns.
    types: dict[str, list[str]] = Field(default_factory=dict[str, list[str]])


@dataclass(frozen=True, slots=True)
class Record:
    """One visible row. `label` is None for a port that must not see labels."""

    row_id: str
    split: Split
    values: Mapping[str, JsonValue]
    label: str | None


# An apply block: one pure function from config, loaded models and a table to a table. The
# executor calls it on the train and dev rows, and the chain predictor on new rows.
type ApplyFunction = Callable[
    [BaseModel, Mapping[str, Predictor], Sequence[Mapping[str, JsonValue]]],
    list[dict[str, JsonValue]],
]


@dataclass(frozen=True, slots=True)
class ModelValue:
    name: str  # the folder of the artifact under `artifacts/`
    directory: Path
    upstream: UpstreamRun | None = None  # set for a model of another task


@dataclass(frozen=True, slots=True)
class ModelSet:
    models: tuple[ModelValue, ...]


@dataclass(frozen=True, slots=True)
class ThresholdValue:
    decision: Decision
    dev_correct: int


@dataclass(frozen=True, slots=True)
class ChainValue:
    directory: Path


@dataclass(frozen=True, slots=True)
class ChainStep:
    """One apply step, as the chain will run it again."""

    step: str
    block: "Block"
    config: BaseModel
    table_port: str
    models: Mapping[str, str]  # port name to member name


@dataclass(frozen=True, slots=True)
class Table:
    """A table of rows or predictions.

    `recipe` is the list of apply steps that leads from a new input to this table, and `members`
    the models they need. `recipe` is None when the table cannot be built again at prediction time.
    """

    records: tuple[Record, ...]
    recipe: tuple[ChainStep, ...] | None = ()
    members: Mapping[str, ModelValue] = field(default_factory=dict[str, ModelValue])


@dataclass(frozen=True, slots=True)
class PairRow:
    """One row that a pair model trains or is measured on."""

    row_id: str
    inputs: Mapping[str, JsonValue]
    match: str  # "yes" or "no"


@dataclass(frozen=True, slots=True)
class PairRows:
    """What a pair trainer writes from its own ports: train cases and dev cases."""

    train: tuple[PairRow, ...]
    dev: tuple[PairRow, ...]


class TrainJob(Protocol):
    def __call__(
        self,
        step: str,
        method: str,
        params: Mapping[str, int | str],
        *,
        folder: str,
        data: PairRows | None = None,
    ) -> ModelValue:
        """Run one training job and leave its artifact in `artifacts/<folder>`."""
        ...


@dataclass(frozen=True, slots=True)
class BlockContext:
    """What a block gets. It holds no project and no protected store."""

    step: str
    seed: int
    label_field: str
    labels: tuple[str, ...]
    max_accepted_error: str
    dataset_hash: str
    rows: Table  # the visible train and dev rows; empty for every block but a source
    out_dir: Path  # where a freeze block writes
    train: TrainJob
    shape: Shape = Shape.CLASSIFY
    unit_fields: tuple[str, ...] = ()  # of a Match task
    # of a freeze step: a plugin block is upstream of its threshold or its comparators
    plugin_inputs: bool = False
    upstream: ModelValue | None = None  # what `model.from_task` gives
    # Of a run that uses another task: the class, the allow list and the runs it came from.
    privacy: Mapping[str, JsonValue] | None = None


class Package(Protocol):
    """The installed package of a plugin block."""

    @property
    def name(self) -> str: ...

    @property
    def version(self) -> str: ...

    @property
    def loaded(self) -> str:
        """The hash of every file of the package as loaded; "" when they cannot be listed."""
        ...

    def current(self) -> str:
        """The same hash of the files on disk now."""
        ...


type RunFunction = Callable[[BlockContext, BaseModel, Mapping[str, object]], dict[str, object]]


@dataclass(frozen=True, slots=True, eq=False)
class Block:
    """An apply block has `apply`; every other block has `run`."""

    descriptor: BlockDescriptor
    run: RunFunction | None = None
    apply: ApplyFunction | None = None
    # An apply block whose function needs `shape_config` keys of the task: `bind` adds them to
    # the config, and the chain stores and reads it as `bound_model`.
    bind: Callable[[BaseModel, Mapping[str, JsonValue]], BaseModel] | None = None
    bound_model: type[BaseModel] | None = None
    loads: tuple[str, ...] = ()  # registry models the block loads without naming them in config
    package: Package | None = None  # set by the core for a plugin block, and for no other
    # `source_hash` as the process loaded the block. "": the step has no key and is never reused.
    code: str = field(init=False)

    def __post_init__(self) -> None:
        code = source_hash(self) if self.package is None else self.package.loaded
        object.__setattr__(self, "code", code)


def is_table(kind: str) -> bool:
    """True for a type that holds rows: every built-in table, and every type a plugin declares."""
    return kind not in (MODEL, MODELS, THRESHOLD, CHAIN)


def source_hash(block: Block) -> str:
    """The hash, on disk now, of the code of the block: the file that defines its function, or
    every file of the package of a plugin."""
    if block.package is not None:
        return block.package.current()
    function = block.apply if block.run is None else block.run
    assert function is not None  # noqa: S101 - a block has `run` or `apply`
    source = inspect.getsourcefile(function)
    assert source is not None  # noqa: S101 - a block is written in a file
    return sha256_file(Path(source))


def expect[T](inputs: Mapping[str, object], port: str, kind: type[T]) -> T:
    """Return the input of `port`. The checker has made sure of its type."""
    value = inputs[port]
    if not isinstance(value, kind):
        msg = f"port {port} holds the wrong type"
        raise TypeError(msg)
    return value
