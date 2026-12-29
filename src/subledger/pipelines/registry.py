"""The built-in blocks by `name@version`. Plugin blocks are a later slice."""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Final

from subledger.pipelines.builtin import (
    apply,
    assign,
    chain,
    fit,
    pairs,
    rows,
    score,
    tasks,
    train,
)
from subledger.pipelines.types import Block

__all__ = ["BUILTIN_BLOCKS"]

BUILTIN_BLOCKS: Final[Mapping[str, Block]] = MappingProxyType(
    {
        f"{block.descriptor.name}@{block.descriptor.version}": block
        for family in (rows, train, pairs, score, assign, apply, fit, chain, tasks)
        for block in family.BLOCKS
    }
)
