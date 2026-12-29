"""The `local-cpu` trainers: the three counting baselines and TF-IDF with logistic regression.

A trainer submits one job for each model. The job does not read the rows on its ports: it trains
on the run's train file and measures on its dev file. Those hold exactly the rows of the `fit`
and `tune` ports only while `rows.select` is the only source of rows (rule V5 allows no other).
A second kind of source needs a trainer that writes its own files from its ports.
"""

from collections.abc import Mapping
from typing import Final

from pydantic import BaseModel, ConfigDict, Field, StrictInt

from subledger.pipelines.types import (
    COMPARATORS,
    MODEL,
    MODELS,
    ROWS,
    Block,
    BlockContext,
    BlockDescriptor,
    ModelSet,
    NoConfig,
    Port,
)
from subledger.shapes.enums import Shape

__all__ = ["BLOCKS", "TfidfConfig"]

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


BLOCKS: Final = (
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
)
