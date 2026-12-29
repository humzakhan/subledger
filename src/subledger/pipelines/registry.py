"""The blocks by `name@version`: those that ship, and those of installed packages."""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Final

from subledger.backends.base import ArtifactManifest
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
from subledger.pipelines.chain import ChainPredictor, load_chain
from subledger.pipelines.plugins import Skipped, load_plugins
from subledger.pipelines.types import Block, source_hash

__all__ = ["BUILTIN_BLOCKS", "Registry", "load_blocks", "load_unvetted_chain_predictor"]

BUILTIN_BLOCKS: Final[Mapping[str, Block]] = MappingProxyType(
    {
        f"{block.descriptor.name}@{block.descriptor.version}": block
        for family in (rows, train, pairs, score, assign, apply, fit, chain, tasks)
        for block in family.BLOCKS
    }
)


@dataclass(frozen=True, slots=True)
class Registry:
    blocks: Mapping[str, Block]  # the built-in blocks first
    skipped: tuple[Skipped, ...]  # the plugins that are not registered


def load_blocks(builtin: Mapping[str, Block] = BUILTIN_BLOCKS) -> Registry:
    """`builtin` and the installed plugins. A plugin replaces none of `builtin`."""
    plugins, skipped = load_plugins(builtin)
    return Registry({**builtin, **plugins}, tuple(skipped))


def _plugin_block(uses: str, code: str | None) -> Block | None:
    """The installed plugin block, if its package is still the one that was frozen."""
    block = load_blocks().blocks.get(uses)
    if block is None or block.package is None:
        return None
    # both as this process loaded the package and as it is on disk now
    if code is not None and (block.code != code or source_hash(block) != code):
        return None
    return block


def load_unvetted_chain_predictor(artifact_dir: Path, manifest: ArtifactManifest) -> ChainPredictor:
    """Build the predictor of a chain that may hold installed plugin blocks and predictors. It is
    here because it needs the registry, which imports the chain module."""
    return load_chain(artifact_dir, manifest, plugins=_plugin_block)
