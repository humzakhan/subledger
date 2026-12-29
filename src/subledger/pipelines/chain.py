"""The chain artifact: freeze it, and load it as a predictor (ADR-028).

The chain holds the apply steps, the threshold and a copy of each model they need. Its manifest
lists each member with the SHA-256 of that member's manifest, so `verify_manifest` sees a change
in any of them. It runs the same block functions as the executor did on the train and dev rows.

A chain holds built-in blocks and built-in predictors only (REQ-015-06), and the loader checks
that again. The scorer checks every member too (SPEC-007 section 1.2b).
"""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Final

from pydantic import BaseModel, ConfigDict, ValidationError

from subledger.backends.base import (
    DECISION_FILE,
    MANIFEST_FILE,
    MEMBERS_DIR,
    ArtifactFile,
    ArtifactManifest,
    ArtifactMember,
    Predictor,
    UpstreamRun,
    verify_manifest,
)
from subledger.backends.builtin_predictors import is_builtin_predictor
from subledger.backends.predictions import (
    DEV_PREDICTIONS_FILE,
    DevPrediction,
    write_dev_predictions,
)
from subledger.backends.registry import load_predictor, read_member_manifest
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.fsio import atomic_write_bytes
from subledger.core.ids import canonical_json, sha256_file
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
    ChainValue,
    ModelSet,
    Table,
    ThresholdValue,
)
from subledger.shapes.enums import Shape

__all__ = ["CHAIN_FILE", "ChainPredictor", "freeze_chain", "load_chain_predictor"]

CHAIN_FILE: Final = "chain.json"


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class _Step(_Model):
    step: str
    uses: str  # "name@version"
    config: dict[str, JsonValue]
    models: dict[str, str]  # port name to member name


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
    """True for a built-in predictor that may be a member: a chain holds no chain."""
    return name != "chain" and is_builtin_predictor(name)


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
    steps: list[_Step] = []
    for item in output.recipe:
        uses = f"{item.block.descriptor.name}@{item.block.descriptor.version}"
        if _shipped_block(uses) is not item.block:
            text = "a chain holds built-in blocks only."
            path = f"/steps/{item.step}"
            raise _refuse("V4", path, text, expected="built-in block", actual="other block")
        config = item.config.model_dump(mode="json")
        steps.append(_Step(step=item.step, uses=uses, config=config, models=dict(item.models)))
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
    if any(not _shipped_predictor(manifest.predictor) for manifest in manifests.values()):
        text = "a chain holds built-in predictors only."
        expected = "built-in predictor"
        raise _refuse("V4", pointer, text, expected=expected, actual="other predictor")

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
        predictor="chain",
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
    """Build the predictor of a verified chain directory."""
    if CHAIN_FILE not in {entry.path for entry in manifest.files}:
        raise _invalid()
    try:
        chain = _ChainFile.model_validate_json((artifact_dir / CHAIN_FILE).read_bytes())
    except (OSError, ValidationError) as err:
        raise _invalid() from err
    listed = {member.name: member for member in manifest.members}
    loaded: dict[str, Predictor] = {}
    steps: list[tuple[Block, BaseModel, Mapping[str, Predictor]]] = []
    for step in chain.steps:
        block = _shipped_block(step.uses)
        if block is None:
            raise _invalid()
        ports = block.descriptor.inputs
        if set(step.models) != {port for port, spec in ports.items() if MODEL in spec.accepts}:
            raise _invalid()
        try:
            model = block.bound_model or block.descriptor.config_model
            config = model.model_validate(step.config)
        except ValidationError as err:
            raise _invalid() from err
        models: dict[str, Predictor] = {}
        for port, name in step.models.items():
            if name not in listed:
                raise _invalid()
            if name not in loaded:
                member = read_member_manifest(artifact_dir, listed[name])
                # The labels of another task stay inside the chain: its steps only filter on them.
                own = listed[name].upstream is None
                if not _shipped_predictor(member.predictor) or (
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
