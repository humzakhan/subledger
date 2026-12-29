"""Rules V9, V10 and V11 of SPEC-015: where a step runs, what model it names and what it costs.

Pure checks over values that `api` opens. A hint never suggests changing privacy, limits, the
gate or an allow list.
"""

from collections.abc import Mapping, Sequence
from typing import Final, get_args

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.privacy import Destination, DestinationKind, PrivacyPolicy, enforce_privacy
from subledger.hardware.fit import fits
from subledger.hardware.profile import HardwareProfile
from subledger.pipelines.checker import CheckedStep
from subledger.pipelines.faults import Faults
from subledger.registry.loader import Registry
from subledger.registry.models import ModelEntry, Quant
from subledger.taskspec.models import MAX_PARAMS, LimitsSpec

__all__ = ["check_destination", "check_models", "check_quotes", "model_of"]

# The config fields by which a block names a registry model.
_MODEL_FIELDS: Final = ("base_model", "model")


def model_of(step: CheckedStep) -> str | None:
    """The registry model that the config of the step names, else None."""
    config = step.config.model_dump(mode="json")
    named = (config.get(field) for field in _MODEL_FIELDS)
    return next((value for value in named if isinstance(value, str)), None)


def check_destination(
    step: CheckedStep,
    policy: PrivacyPolicy,
    destination: tuple[str, bool, bool],  # backend name, data leaves the machine, needs network
    faults: Faults,
) -> None:
    """V9: the backend of the step may receive the privacy class of the task.

    The item keeps the code of a privacy refusal, so that the command exits 8 as `run start` does.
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
            ("steps", step.name, "uses"),
            "the backend of this step may not receive the data of this task.",
            expected="a backend that the privacy class of the task allows",
            actual="data would leave this machine",
            next_tool="block_list",
            hint="Use a block whose backend runs on this machine.",
            code=ErrorCode.E_PRIVACY_REFUSED,
        )


def _too_large(entry: ModelEntry, limits: LimitsSpec) -> str | None:
    if entry.params_total is None or entry.params_total > min(MAX_PARAMS, limits.max_params):
        return "above the parameter limit"
    if limits.max_memory_mb is not None:
        needed = max(entry.memory_mb.values(), default=None)
        if needed is None or needed > limits.max_memory_mb:
            return "above the memory limit"
    return None


def check_models(
    steps: Sequence[CheckedStep],
    registry: Registry,
    limits: LimitsSpec,
    hardware: HardwareProfile,
    faults: Faults,
) -> None:
    """V10: each model that a step names is verified, within the limits and fits this machine."""
    for step in steps:
        model_id = model_of(step)
        if model_id is None:
            continue
        entry = next((item for item in registry.entries if item.id == model_id), None)
        if entry is None or not entry.verified:
            reason = "unknown model" if entry is None else "unverified model"
        else:
            quant = step.config.model_dump(mode="json").get("quant")
            # With no quantisation named, the largest need the entry lists must fit.
            listed: list[Quant] = [
                q for q in get_args(Quant) if q in entry.memory_mb and quant in (None, q)
            ]
            reason = _too_large(entry, limits)
            if reason is None and not (
                listed and all(fits(entry, q, hardware).fits for q in listed)
            ):
                reason = "does not fit this machine"
        if reason is not None:
            faults.add(
                "V10",
                ("steps", step.name, "config"),
                "the model of this step cannot be used.",
                expected="a verified model within the limits of the task that fits this machine",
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
