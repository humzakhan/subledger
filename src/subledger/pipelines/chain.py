"""The chain artifact: freeze it, and load it as a predictor (ADR-028).

The chain holds the apply steps, the threshold and a copy of each model they need. Its manifest
lists each member with the SHA-256 of that member's manifest, so `verify_manifest` sees a change
in any of them. It runs the same block functions as the executor did on the train and dev rows.

A chain with the predictor `chain` holds built-in blocks and built-in predictors only, and its
loader checks that again. A chain that serves a plugin step, or holds a model with another
predictor, gets the predictor `chain-unvetted` (REQ-015-42). That name is not on the built-in
list, so the scorer refuses it on a real holdout before the charge (SPEC-007 section 1.2b).
"""

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Final

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from subledger.backends.base import (
    DECISION_FILE,
    MANIFEST_FILE,
    MEMBERS_DIR,
    ArtifactFile,
    ArtifactManifest,
    ArtifactMember,
    Predictor,
    UpstreamRun,
    sibling_artifacts,
    verify_manifest,
)
from subledger.backends.builtin_predictors import PREDICTOR_GROUP, is_builtin_predictor
from subledger.backends.installed import installed
from subledger.backends.predictions import (
    DEV_PREDICTIONS_FILE,
    DevPrediction,
    write_dev_predictions,
)
from subledger.backends.registry import load_predictor, read_member_manifest
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.fsio import atomic_write_bytes
from subledger.core.ids import canonical_json, sha256_bytes, sha256_file
from subledger.core.privacy import Destination, DestinationKind, PrivacyPolicy, enforce_privacy
from subledger.core.types import JsonValue
from subledger.pipelines.builtin import apply as apply_family
from subledger.pipelines.builtin import assign as assign_family
from subledger.pipelines.builtin import pairs as pairs_family
from subledger.pipelines.builtin import score as score_family
from subledger.pipelines.builtin import tasks as tasks_family
from subledger.pipelines.reuse import copy_artifact
from subledger.pipelines.types import (
    COMPARATORS,
    MATCH_COMPARATORS,
    MODEL,
    Block,
    BlockContext,
    ChainStep,
    ChainValue,
    ModelSet,
    Table,
    ThresholdValue,
)
from subledger.shapes.enums import Shape

__all__ = [
    "CHAIN_FILE",
    "ChainPredictor",
    "PluginLookup",
    "freeze_chain",
    "load_chain",
    "load_chain_predictor",
]

CHAIN_FILE: Final = "chain.json"
_UNVETTED: Final = "chain-unvetted"
_CHAINS: Final = ("chain", _UNVETTED)  # a chain holds no chain

type PluginLookup = Callable[[str, str | None], Block | None]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class _Step(_Model):
    step: str
    uses: str  # "name@version"
    config: dict[str, JsonValue]
    models: dict[str, str]  # port name to member name
    # Of a plugin step: the code hash of its package. A built-in step has none.
    code: str | None = Field(default=None, exclude_if=lambda value: value is None)


class _Privacy(_Model):
    """Of a chain that holds the model of another task (SPEC-015 section 1.10)."""

    privacy_class: str
    privacy_allow: list[str]
    upstream: list[UpstreamRun]


class _ChainFile(_Model):
    steps: list[_Step]
    privacy: _Privacy | None = None  # no key in a chain of one task


def _refuse(rule: str, path: str, text: str, *, expected: str, actual: str) -> SubledgerError:
    return SubledgerError(
        ErrorCode.E_PIPELINE_INVALID,
        f"{rule} {path}: {text}",
        path=path,
        expected=expected,
        actual=actual,
        next_tool="pipeline_check",
    )


def _shipped_block(uses: str) -> Block | None:
    families = (apply_family, pairs_family, score_family, assign_family, tasks_family)
    for block in (block for family in families for block in family.BLOCKS):
        if f"{block.descriptor.name}@{block.descriptor.version}" == uses:
            return block
    return None


def _shipped_predictor(name: str) -> bool:
    """True for a built-in predictor that may be a member."""
    return name not in _CHAINS and is_builtin_predictor(name)


def _installed_predictor(name: str) -> bool:
    """True for any installed predictor that may be a member of an unvetted chain."""
    return name not in _CHAINS and any(p.name == name for p in installed(PREDICTOR_GROUP)[0])


def _served_steps(recipe: Sequence[ChainStep]) -> list[_Step]:
    """The steps as the chain stores them. `E_PIPELINE_INVALID` for a foreign block."""
    steps: list[_Step] = []
    for item in recipe:
        uses = f"{item.block.descriptor.name}@{item.block.descriptor.version}"
        plugin = item.block.package is not None
        if not plugin and _shipped_block(uses) is not item.block:
            text = "a chain holds built-in blocks only."
            path = f"/steps/{item.step}"
            raise _refuse("V4", path, text, expected="built-in block", actual="other block")
        config = item.config.model_dump(mode="json")
        steps.append(
            _Step(
                step=item.step,
                uses=uses,
                config=config,
                models=dict(item.models),
                code=(item.block.code or None) if plugin else None,
            )
        )
    return steps


def freeze_chain(
    context: BlockContext, output: Table, threshold: ThresholdValue, baselines: ModelSet
) -> ChainValue:
    """Write `context.out_dir` as one artifact. `E_PIPELINE_INVALID` for a foreign part."""
    pointer = f"/steps/{context.step}"
    if not output.recipe:
        text = "this output cannot be built again for a new input."
        raise _refuse(
            "V8", pointer, text, expected="output of apply steps", actual="not rebuildable"
        )
    steps = _served_steps(output.recipe)
    # A plugin that reaches the threshold or the comparators decides what the gate judges by.
    unvetted = context.plugin_inputs or any(item.block.package for item in output.recipe)
    match = context.shape is Shape.MATCH
    required = MATCH_COMPARATORS if match else COMPARATORS
    if not set(required) <= {model.name for model in baselines.models}:
        text = "a required comparator is missing."
        path = f"{pointer}/in/baselines"
        expected = " and ".join(required)
        raise _refuse("V8", path, text, expected=expected, actual="comparator missing")
    manifests = {
        name: verify_manifest(model.directory) for name, model in sorted(output.members.items())
    }
    if not all(_installed_predictor(manifest.predictor) for manifest in manifests.values()):
        text = "a model of a chain needs an installed predictor, and a chain holds no chain."
        expected = "installed predictor"
        raise _refuse("V4", pointer, text, expected=expected, actual="other predictor")
    if any(sibling_artifacts(output.members[n].directory, m) for n, m in manifests.items()):
        text = (
            "a chain cannot hold a joined model (lookup-first or blend), "
            "which answers with models in folders beside it."
        )
        raise _refuse("V4", pointer, text, expected="one model", actual="joined model")
    unvetted = unvetted or not all(_shipped_predictor(m.predictor) for m in manifests.values())

    out = context.out_dir
    out.mkdir(parents=True)
    members: list[ArtifactMember] = []
    for name in manifests:
        model = output.members[name]
        target = out / MEMBERS_DIR / name
        copy_artifact(model.directory, target)  # with the `members/` of the member
        digest = sha256_file(target / MANIFEST_FILE)
        members.append(ArtifactMember(name=name, manifest_sha256=digest, upstream=model.upstream))

    content = _ChainFile(steps=steps).model_dump(exclude={"privacy"})
    if any(member.upstream is not None for member in members):
        content["privacy"] = _Privacy.model_validate(context.privacy).model_dump()
    atomic_write_bytes(out / CHAIN_FILE, canonical_json(content))
    atomic_write_bytes(out / DECISION_FILE, canonical_json(threshold.decision.model_dump()))
    dev = [record for record in output.records if record.split == "dev"]
    listed = [CHAIN_FILE, DECISION_FILE]
    if not match:  # the dev predictions file holds labels: links are kept in `steps/`
        listed.append(DEV_PREDICTIONS_FILE)
        write_dev_predictions(
            out / DEV_PREDICTIONS_FILE,
            [
                DevPrediction(
                    record.row_id,
                    str(record.values["label"]),
                    float(str(record.values["confidence"])),
                )
                for record in dev
            ],
        )
    chain = ArtifactManifest(
        format_version=1,
        files=[
            ArtifactFile(
                path=name, sha256=sha256_file(out / name), bytes=(out / name).stat().st_size
            )
            for name in sorted(listed)
        ],
        base_model="chain",
        method="chain",
        adapter_format="json",
        predictor=_UNVETTED if unvetted else "chain",
        label_field=context.label_field,
        labels=list(context.labels),
        trained_on={
            "dataset_hash": context.dataset_hash,
            "n_train": sum(record.split == "train" for record in output.records),
            "n_dev": len(dev),
            "dev_correct": threshold.dev_correct,
        },
        library_versions={
            name: version
            for manifest in manifests.values()
            for name, version in manifest.library_versions.items()
        },
        seeds={"seed": context.seed},
        members=members,
        output_kind="links" if match else "label",
    )
    atomic_write_bytes(out / MANIFEST_FILE, canonical_json(chain.model_dump(mode="json")))
    return ChainValue(out)


class ChainPredictor:
    def __init__(
        self,
        manifest: ArtifactManifest,
        steps: Sequence[tuple[Block, BaseModel, Mapping[str, Predictor]]],
        privacy: Mapping[str, JsonValue] | None = None,
    ) -> None:
        self.manifest = manifest
        self.privacy = privacy  # None for a chain of one task
        self._steps = steps

    def check_privacy(self, policy: PrivacyPolicy) -> None:
        """V9 again, for the class the task has now: it may be stricter than when the chain was
        made. It calls no block. Call it before `predict`."""
        for block, _config, _models in self._steps:
            if block.package is not None and block.descriptor.data_leaves_machine:
                destination = Destination(
                    kind=DestinationKind.BACKEND,
                    name=block.descriptor.name,
                    data_leaves_machine=True,
                    requires_network=True,
                )
                enforce_privacy(policy, destination)

    def predict(self, inputs: Sequence[Mapping[str, JsonValue]]) -> list[dict[str, JsonValue]]:
        table: Sequence[Mapping[str, JsonValue]] = inputs
        outputs: list[dict[str, JsonValue]] = []
        for block, config, models in self._steps:
            assert block.apply is not None  # noqa: S101 - an apply block has `apply`
            outputs = block.apply(config, models, table)
            table = outputs
        return outputs


def _invalid() -> SubledgerError:
    return SubledgerError(ErrorCode.E_VALIDATION, "The chain artifact is not valid.")


def load_chain_predictor(artifact_dir: Path, manifest: ArtifactManifest) -> ChainPredictor:
    """Build the predictor of a verified chain directory: built-in parts only."""
    return load_chain(artifact_dir, manifest, plugins=None)


def _read_chain(artifact_dir: Path, manifest: ArtifactManifest) -> _ChainFile:
    """The steps of a chain, from bytes that have the hash in `manifest`."""
    hashes = {entry.path: entry.sha256 for entry in manifest.files}
    if CHAIN_FILE not in hashes:
        raise _invalid()
    try:
        content = (artifact_dir / CHAIN_FILE).read_bytes()
        if sha256_bytes(content) != hashes[CHAIN_FILE]:  # changed since the directory was verified
            raise _invalid()
        return _ChainFile.model_validate_json(content)
    except (OSError, ValidationError) as err:
        raise _invalid() from err


def _step_config(block: Block, step: _Step, index: int) -> BaseModel:
    try:
        model = block.bound_model or block.descriptor.config_model
        return model.model_validate(step.config)
    except (Exception, SystemExit) as err:
        if isinstance(err, ValidationError) or block.package is None:
            raise _invalid() from err
        raise _refuse(
            "V1",
            f"/steps/{index}/config",
            f"the config check of the plugin block {step.uses} failed.",
            expected="a config that the block reads",
            actual="fault",
        ) from None  # its message may hold row text


def load_chain(
    artifact_dir: Path, manifest: ArtifactManifest, *, plugins: PluginLookup | None
) -> ChainPredictor:
    """Build a chain. `plugins` finds a plugin block by its name and frozen code hash; with it
    the chain may also hold installed predictors. None: built-in parts only."""
    unvetted = plugins is not None
    chain = _read_chain(artifact_dir, manifest)
    listed = {member.name: member for member in manifest.members}
    loaded: dict[str, Predictor] = {}
    steps: list[tuple[Block, BaseModel, Mapping[str, Predictor]]] = []
    for index, step in enumerate(chain.steps):
        block = _shipped_block(step.uses)
        if block is None and plugins is not None:
            block = plugins(step.uses, step.code)
        if block is None:
            raise _invalid()
        ports = block.descriptor.inputs
        if set(step.models) != {port for port, spec in ports.items() if MODEL in spec.accepts}:
            raise _invalid()
        config = _step_config(block, step, index)
        models: dict[str, Predictor] = {}
        for port, name in step.models.items():
            if name not in listed:
                raise _invalid()
            if name not in loaded:
                member = read_member_manifest(artifact_dir, listed[name])
                allowed = _installed_predictor if unvetted else _shipped_predictor
                # The labels of another task stay inside the chain: its steps only filter on them.
                own = listed[name].upstream is None
                if not allowed(member.predictor) or (
                    own and not set(member.labels) <= set(manifest.labels)
                ):
                    raise _invalid()
                loaded[name] = load_predictor(artifact_dir / MEMBERS_DIR / name, member)
            models[port] = loaded[name]
        steps.append((block, config, models))
    # Without its class, a chain that holds another task's model could be read as looser.
    if not steps or (chain.privacy is None and any(m.upstream for m in manifest.members)):
        raise _invalid()
    privacy = None if chain.privacy is None else chain.privacy.model_dump(mode="json")
    return ChainPredictor(manifest, steps, privacy)
