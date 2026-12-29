"""Rules V9, V10 and V11 of SPEC-015: where a step runs, what model it names and what it costs.

Pure checks over values that `api` opens. A hint never suggests changing privacy, limits, the
gate or an allow list.
"""

from collections.abc import Iterator, Mapping, Sequence
from typing import Final, get_args

from pydantic import BaseModel

from subledger.backends.torch_common.lora import needs_four_bit
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.privacy import Destination, DestinationKind, PrivacyPolicy, enforce_privacy
from subledger.core.types import JsonValue
from subledger.hardware.fit import fits
from subledger.hardware.profile import HardwareProfile
from subledger.pipelines.checker import CheckedStep
from subledger.pipelines.faults import Faults
from subledger.pipelines.types import Block
from subledger.registry.loader import Registry
from subledger.registry.models import ModelEntry, ModelKind, Quant
from subledger.taskspec.models import MAX_PARAMS, LimitsSpec

__all__ = [
    "check_destination",
    "check_models",
    "check_plugins",
    "check_quotes",
    "model_uses",
]

# A config field of this name holds a model, even one that the registry does not have.
_MODEL_FIELDS: Final = ("base_model", "model")
# These kinds need no weights, so they may list no memory need (SPEC-010 section 1.1).
_NO_WEIGHTS: Final = (ModelKind.CLASSICAL, ModelKind.RULES)


def _strings(value: object, field: str) -> Iterator[tuple[str, str]]:
    """Every string of a config, keys included, with the name of the field that holds it."""
    if isinstance(value, str):
        yield field, value
    elif isinstance(value, dict):
        entries: dict[str, object] = dict(value)  # pyright: ignore[reportUnknownArgumentType] - JSON
        for key, item in entries.items():
            yield "", key
            yield from _strings(item, key)
    elif isinstance(value, list):
        items: list[object] = list(value)  # pyright: ignore[reportUnknownArgumentType] - JSON
        for item in items:
            yield from _strings(item, field)


def _models_of(config: BaseModel, loads: Sequence[str], registry: Registry) -> tuple[str, ...]:
    """The models that a step loads: named in any field of its config, or by its block."""
    known = {entry.id for entry in registry.entries}
    document: dict[str, JsonValue] = config.model_dump(mode="json")
    named = (
        value for field, value in _strings(document, "") if value in known or field in _MODEL_FIELDS
    )
    return tuple(dict.fromkeys((*loads, *named)))


def check_destination(
    step: str,
    policy: PrivacyPolicy,
    destination: tuple[str, bool, bool],  # backend name, data leaves the machine, needs network
    faults: Faults,
) -> None:
    """V9: the backend of the step may receive the privacy class of the task.

    The item keeps the code of a privacy refusal, so that a file with no other fault exits 8 as
    `run start` does.
    """
    name, leaves, network = destination
    try:
        enforce_privacy(
            policy,
            Destination(
                kind=DestinationKind.BACKEND,
                name=name,
                data_leaves_machine=leaves,
                requires_network=network,
            ),
        )
    except SubledgerError:
        faults.add(
            "V9",
            ("steps", step, "uses"),
            "the backend of this step may not receive the data of this task.",
            expected="a backend that the privacy class of the task allows",
            actual="data would leave this machine",
            next_tool="block_list",
            hint="Use a block whose backend runs on this machine.",
            code=ErrorCode.E_PRIVACY_REFUSED,
        )


def check_plugins(blocks: Mapping[str, Block], policy: PrivacyPolicy, faults: Faults) -> None:
    """V9 for a plugin block that says data leaves the machine."""
    for step, block in blocks.items():
        if block.package is not None and block.descriptor.data_leaves_machine:
            check_destination(step, policy, (block.descriptor.name, True, True), faults)


def _precision(entry: ModelEntry, named: object, hardware: HardwareProfile) -> Quant:
    """The `memory_mb` key a step loads: its `quant`, else what the training methods load.

    A frozen embedding model and an encoder run in float32 at any size. Above the QLoRA size a
    CUDA card loads any other model in 4 bits.
    Else a generative model loads 16 bits and a reranker 32 (SPEC-009 sections 1.4 and 1.6).
    """
    given = next((quant for quant in get_args(Quant) if quant == named), None)
    if given is not None:
        return given
    float32_only = entry.kind in (ModelKind.EMBEDDING, ModelKind.ENCODER)
    four_bit = not float32_only and needs_four_bit(entry.params_total)
    if four_bit and hardware.accelerator != "mlx":
        return "q4"
    return "fp16" if entry.kind is ModelKind.GENERATIVE else "fp32"


def model_uses(
    config: BaseModel, loads: Sequence[str], registry: Registry, hardware: HardwareProfile
) -> dict[str, JsonValue]:
    """Each model that a step loads, with its revision and precision, for the step key."""
    entries = {entry.id: entry for entry in registry.entries}
    named = config.model_dump(mode="json").get("quant")
    found: dict[str, JsonValue] = {}
    for model_id in _models_of(config, loads, registry):
        entry = entries.get(model_id)
        if entry is None:
            found[model_id] = None
            continue
        found[model_id] = {
            "revision": entry.revision,
            "precision": _precision(entry, named, hardware),
        }
    return found


def _unusable(
    entry: ModelEntry, quant: Quant, limits: LimitsSpec, hardware: HardwareProfile
) -> str | None:
    if entry.params_total is None or entry.params_total > min(MAX_PARAMS, limits.max_params):
        return "above the parameter limit"
    if entry.kind in _NO_WEIGHTS and not entry.memory_mb:
        return None
    needed = entry.memory_mb.get(quant)
    if limits.max_memory_mb is not None and (needed is None or needed > limits.max_memory_mb):
        return "above the memory limit"
    if needed is None or not fits(entry, quant, hardware).fits:
        return "does not fit this machine"
    return None


def check_models(  # noqa: PLR0913, PLR0917 - what the rule reads
    steps: Sequence[CheckedStep],
    registry: Registry,
    limits: LimitsSpec,
    hardware: HardwareProfile,
    faults: Faults,
    runs_on: Mapping[str, Sequence[str]],
) -> None:
    """V10: each model that a step loads is verified, within the limits and fits this machine.

    `runs_on` gives, for a step whose job has its own backend, the accelerators that backend
    needs one of.
    """
    entries = {entry.id: entry for entry in registry.entries}
    for step in steps:
        named = step.config.model_dump(mode="json").get("quant")
        for model_id in _models_of(step.config, step.block.loads, registry):
            entry = entries.get(model_id)
            if entry is None:
                reason = "unknown model"
            elif not entry.verified:
                reason = "unverified model"
            else:
                quant = _precision(entry, named, hardware)
                reason = _unusable(entry, quant, limits, hardware)
                needed = runs_on.get(step.name)
                if reason is None and needed is not None and hardware.accelerator not in needed:
                    reason = "does not fit this machine"
            if reason is None:
                continue
            if model_id in step.block.loads:  # no config field to change: name the block
                faults.add(
                    "V10",
                    ("steps", step.name, "uses"),
                    f"the block loads {model_id}, which cannot be used.",
                    expected="a verified model that is within the limits and fits this machine",
                    actual=reason,
                    next_tool="block_list",
                    hint="Use another block with the same output.",
                )
            else:
                faults.add(
                    "V10",
                    ("steps", step.name, "config"),
                    "a model of this step cannot be used.",
                    expected="a verified model that is within the limits and fits this machine",
                    actual=reason,
                    choices=sorted(item.id for item in registry.entries if item.verified),
                    next_tool="block_show",
                    hint="Name another model in the config of the step.",
                )


def check_quotes(quotes_micro_usd: Mapping[str, int], faults: Faults) -> None:
    """V11: a pipeline may spend nothing."""
    for step, quote in quotes_micro_usd.items():
        if quote > 0:
            faults.add(
                "V11",
                ("steps", step, "uses"),
                "this step has a cost, and a pipeline may spend nothing.",
                expected="a quote of zero",
                actual="a quote above zero",
                next_tool="block_list",
                hint="Use a block that runs at no cost.",
            )
