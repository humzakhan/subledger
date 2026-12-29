"""The train blocks: the counting baselines, TF-IDF, the pair models and the torch models.

A trainer submits one job for each model. The job does not read the rows on its ports: it trains
on the run's train file and measures on its dev file. Those hold exactly the rows of the `fit`
and `tune` ports only while `rows.select` is the only source of rows (rule V5 allows no other).
A second kind of source needs a trainer that writes its own files from its ports.

The Match pair trainers do that: they turn the pairs of their ports into rows, so their train
rows come from train cases only and their dev rows from dev cases only.
"""

from collections.abc import Mapping
from typing import Final, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, model_validator

from subledger.pipelines.builtin.pair_rows import model_row, pairs_of
from subledger.pipelines.types import (
    COMPARATORS,
    MATCH_COMPARATORS,
    MODEL,
    MODELS,
    PAIRS,
    ROWS,
    Block,
    BlockContext,
    BlockDescriptor,
    ModelSet,
    NoConfig,
    PairRow,
    PairRows,
    Port,
    RunFunction,
    Table,
    expect,
)
from subledger.shapes.enums import Shape

__all__ = [
    "BLOCKS",
    "RERANKER_MODEL",
    "TRAIN_METHODS",
    "EmbeddingHeadConfig",
    "LoraConfig",
    "RerankerConfig",
    "TfidfConfig",
    "TorchConfig",
]

RERANKER_MODEL: Final = "qwen3-reranker-0.6b"
# The methods a block submits for the one model it gives. A job fetches into `artifacts/<method>`,
# so no step that gives a model may bear one of these names.
TRAIN_METHODS: Final = ("tfidf_logreg", "pair_logreg", "pair_reranker", "embedding_head", "lora")
_INSTRUCTION: Final = (
    "Decide whether the two records are the two sides of one transfer of money between "
    "accounts of the same owner."
)

_PORTS: Final = {
    "train": Port(accepts=[ROWS], use="fit"),
    "dev": Port(accepts=[ROWS], use="tune"),
}


class TfidfConfig(BaseModel):
    """A setting left out takes the default of the backend, as `run start` does."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    n_features_log2: StrictInt | None = Field(default=None, ge=1, le=24)
    ngram_max: StrictInt | None = Field(default=None, ge=1, le=5)
    c_milli: StrictInt | None = Field(default=None, ge=1)
    max_iter: StrictInt | None = Field(default=None, ge=1)


class TorchConfig(BaseModel):
    """What each torch step names: where it runs and, in a subclass, what it starts from. A setting
    left out takes the default of the backend. `quant` is what the backend will use, so that rule
    V10 sizes that precision."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    backend: Literal["local-cuda", "local-mlx"]
    max_length: StrictInt | None = Field(default=None, ge=16, le=4096)
    batch_size: StrictInt | None = Field(default=None, ge=1, le=256)


class EmbeddingHeadConfig(TorchConfig):
    """A logistic regression head on the frozen embeddings of one model (SPEC-009 1.4)."""

    base_model: Literal["qwen3-embedding-0.6b"] = "qwen3-embedding-0.6b"
    quant: Literal["fp32"] = "fp32"
    c_milli: StrictInt | None = Field(default=None, ge=1)
    max_iter: StrictInt | None = Field(default=None, ge=1)


def _lora_quant(backend: object, base_model: object) -> Literal["q4", "fp16"]:
    four_bit = base_model == "qwen3.5-4b" and backend == "local-cuda"
    return "q4" if four_bit else "fp16"  # MLX has no 4-bit training


class LoraConfig(TorchConfig):
    """A LoRA adapter on a generative model (REQ-009-34)."""

    base_model: Literal["qwen3.5-0.8b", "qwen3.5-2b", "qwen3.5-4b"]
    quant: Literal["q4", "fp16"] = Field(
        default_factory=lambda data: _lora_quant(data.get("backend"), data.get("base_model")),
        description="Fixed: q4 for qwen3.5-4b on local-cuda, else fp16.",
    )
    epochs: StrictInt | None = Field(default=None, ge=1, le=100)
    learning_rate_micro: StrictInt | None = Field(default=None, ge=1, le=100_000)
    lora_rank: StrictInt | None = Field(default=None, ge=1, le=256)

    @model_validator(mode="after")
    def _fixed_quant(self) -> Self:
        wanted = _lora_quant(self.backend, self.base_model)
        if self.quant != wanted:
            msg = f"quant is fixed at {wanted} for this backend and base model"
            raise ValueError(msg)
        return self


_PAIR_PORTS: Final = {
    "train": Port(accepts=[PAIRS], use="fit"),
    "dev": Port(accepts=[PAIRS], use="tune"),
}


class RerankerConfig(BaseModel):
    """The `pair_reranker` settings of SPEC-009 1.6. A setting left out takes the default of the
    backend. `instruction` is a sentence of the pipeline author, never of a row."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    instruction: StrictStr = Field(default=_INSTRUCTION, min_length=1, max_length=2000)
    max_length: StrictInt | None = Field(default=None, ge=16, le=4096)
    batch_size: StrictInt | None = Field(default=None, ge=1, le=256)
    epochs: StrictInt | None = Field(default=None, ge=1, le=100)
    learning_rate_micro: StrictInt | None = Field(default=None, ge=1, le=100_000)
    lora_rank: StrictInt | None = Field(default=None, ge=1, le=256)


def _pair_rows(table: Table, *, features: bool) -> tuple[PairRow, ...]:
    """One row for each pair of each case. The reranker reads the two texts only."""
    rows: list[PairRow] = []
    for record in table.records:
        for number, item in enumerate(pairs_of(record.values)):
            inputs = model_row(item)
            if not features:
                del inputs["features"]
            rows.append(PairRow(f"{record.row_id}:{number:06d}", inputs, str(item["match"])))
    return tuple(rows)


def _pair_model(
    context: BlockContext,
    method: str,
    params: Mapping[str, int | str],
    inputs: Mapping[str, object],
) -> dict[str, object]:
    features = method == "pair_logreg"
    data = PairRows(
        _pair_rows(expect(inputs, "train", Table), features=features),
        _pair_rows(expect(inputs, "dev", Table), features=features),
    )
    model = context.train(context.step, method, params, folder=context.step, data=data)
    return {"model": model}


def _pair_logreg(
    context: BlockContext, _config: BaseModel, inputs: Mapping[str, object]
) -> dict[str, object]:
    return _pair_model(context, "pair_logreg", {}, inputs)


def _pair_reranker(
    context: BlockContext, config: BaseModel, inputs: Mapping[str, object]
) -> dict[str, object]:
    params: dict[str, int | str] = config.model_dump(exclude_none=True)
    return _pair_model(context, "pair_reranker", params, inputs)


def _match_baselines(
    context: BlockContext, _config: BaseModel, _inputs: Mapping[str, object]
) -> dict[str, object]:
    trained = tuple(
        context.train(context.step, name, {}, folder=name) for name in MATCH_COMPARATORS
    )
    return {"models": ModelSet(trained)}


def _baselines(
    context: BlockContext, _config: BaseModel, _inputs: Mapping[str, object]
) -> dict[str, object]:
    trained = tuple(context.train(context.step, name, {}, folder=name) for name in COMPARATORS)
    return {"models": ModelSet(trained)}


def _tfidf(
    context: BlockContext, config: BaseModel, _inputs: Mapping[str, object]
) -> dict[str, object]:
    params = {key: int(value) for key, value in config.model_dump(exclude_none=True).items()}
    model = context.train(context.step, "tfidf_logreg", params, folder=context.step)
    return {"model": model}


def _torch_model(context: BlockContext, method: str, config: BaseModel) -> dict[str, object]:
    """The backend and the base model are choices of the job, not params of its method."""
    settings = config.model_dump(exclude_none=True, exclude={"backend", "base_model", "quant"})
    params = {key: int(value) for key, value in settings.items()}
    model = context.train(context.step, method, params, folder=context.step)
    return {"model": model}


def _embedding_head(
    context: BlockContext, config: BaseModel, _inputs: Mapping[str, object]
) -> dict[str, object]:
    return _torch_model(context, "embedding_head", config)


def _lora(
    context: BlockContext, config: BaseModel, _inputs: Mapping[str, object]
) -> dict[str, object]:
    return _torch_model(context, "lora", config)


def _torch_trainer(name: str, summary: str, config: type[TorchConfig], run: RunFunction) -> Block:
    """It takes the ports of `train.tfidf_logreg`, so it replaces that block in one step."""
    return Block(
        BlockDescriptor(
            name=name,
            version=1,
            summary=summary,
            shapes=[Shape.CLASSIFY],
            inputs=_PORTS,
            outputs={"model": MODEL},
            config_model=config,
            phase="fit",
            runs_as="job",
            determinism="seeded",
            whole_batch=False,
            source="builtin",
        ),
        run=run,
    )


def _trainer(
    name: str,
    summary: str,
    config: type[BaseModel],
    run: RunFunction,
    loads: tuple[str, ...] = (),
    **kinds: str,
) -> Block:
    """A Match trainer block: `inputs` and `output` name the port types."""
    pairs = kinds["inputs"] == PAIRS
    return Block(
        BlockDescriptor(
            name=name,
            version=1,
            summary=summary,
            shapes=[Shape.MATCH],
            inputs=_PAIR_PORTS if pairs else _PORTS,
            outputs={"model" if pairs else "models": kinds["output"]},
            config_model=config,
            phase="fit",
            runs_as="job",
            determinism="seeded" if pairs else "exact",
            whole_batch=False,
            source="builtin",
        ),
        run=run,
        loads=loads,
    )


BLOCKS: Final = (
    _trainer(
        "train.pair_logreg",
        "Logistic regression on the pair features, on the CPU.",
        NoConfig,
        _pair_logreg,
        inputs=PAIRS,
        output=MODEL,
    ),
    _trainer(
        "train.pair_reranker",
        "A LoRA adapter on a reranker, on an NVIDIA GPU.",
        RerankerConfig,
        _pair_reranker,
        loads=(RERANKER_MODEL,),
        inputs=PAIRS,
        output=MODEL,
    ),
    _trainer(
        "train.match_baselines",
        "The comparators: no_link and exact_rule.",
        NoConfig,
        _match_baselines,
        inputs=ROWS,
        output=MODELS,
    ),
    Block(
        BlockDescriptor(
            name="train.classify_baselines",
            version=1,
            summary="The comparators: majority, keyword rules and payee lookup.",
            shapes=[Shape.CLASSIFY],
            inputs=_PORTS,
            outputs={"models": MODELS},
            config_model=NoConfig,
            phase="fit",
            runs_as="job",
            determinism="exact",
            whole_batch=False,
            source="builtin",
        ),
        run=_baselines,
    ),
    Block(
        BlockDescriptor(
            name="train.tfidf_logreg",
            version=1,
            summary="TF-IDF and logistic regression on the CPU.",
            shapes=[Shape.CLASSIFY],
            inputs=_PORTS,
            outputs={"model": MODEL},
            config_model=TfidfConfig,
            phase="fit",
            runs_as="job",
            determinism="seeded",
            whole_batch=False,
            source="builtin",
        ),
        run=_tfidf,
    ),
    _torch_trainer(
        "train.embedding_head",
        "A logistic regression head on frozen embeddings, on an NVIDIA GPU or Apple silicon.",
        EmbeddingHeadConfig,
        _embedding_head,
    ),
    _torch_trainer(
        "train.lora",
        "A LoRA adapter on a small generative model, on an NVIDIA GPU or Apple silicon.",
        LoraConfig,
        _lora,
    ),
)
