"""Which rung to train next (SPEC-011 section 1.1). Pure: it reads nothing but its arguments.

A rung with no model (majority, keyword rules, payee lookup) is a comparator. Every run trains the
comparators, so the planner never picks one as the next rung and a family pin never blocks one.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from subledger.backends.base import Capabilities
from subledger.backends.torch_common.lora import needs_four_bit
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.core.privacy import Destination, DestinationKind, enforce_privacy
from subledger.hardware.fit import FitResult, fits
from subledger.hardware.profile import HardwareProfile
from subledger.planner.models import (
    DataProfile,
    Plan,
    PlannerRule,
    PlanRung,
    Reason,
    RunSummary,
)
from subledger.registry.loader import Registry
from subledger.registry.models import ModelKind, Quant
from subledger.shapes.descriptors import RungDescriptor, ShapeDescriptor
from subledger.shapes.enums import RungKind
from subledger.shapes.registry import get_descriptor
from subledger.taskspec.loader import spec_hash
from subledger.taskspec.models import MAX_PARAMS, TaskSpec

__all__ = ["CLASSIC", "method_of", "plan", "plan_embedding_benchmark", "plateaued"]

CLASSIC = "classic"  # the family of the M0 rungs
_BUILT = ("M0", "M1")
# M3 rungs that are built: the encoder is, so it is available; the reranker stays not implemented.
_BUILT_KINDS = (RungKind.ENCODER_FINETUNE,)


@dataclass(frozen=True, slots=True)
class _Check:
    backend: str | None = None
    fit: FitResult | None = None
    blocked: Reason | None = None


def method_of(descriptor: ShapeDescriptor, rung: RungDescriptor) -> str:
    """The backend method that trains a rung: the recipe's name for an M0 rung, else its kind."""
    methods = [] if descriptor.recipe is None else descriptor.recipe.training_methods
    return methods[rung.order] if rung.order < len(methods) else rung.kind.value


def _family(descriptor: ShapeDescriptor, rung: RungDescriptor) -> str:
    methods = [] if descriptor.recipe is None else descriptor.recipe.training_methods
    return CLASSIC if rung.order < len(methods) else rung.kind.value


def _allowed(task: TaskSpec, backend: Capabilities) -> bool:
    destination = Destination(
        kind=DestinationKind.BACKEND,
        name=backend.name,
        data_leaves_machine=backend.data_leaves_machine,
        requires_network=backend.requires_network,
    )
    try:
        enforce_privacy(task.privacy, destination)
    except SubledgerError:
        return False
    return True


def _runs_here(backend: Capabilities, hardware: HardwareProfile) -> bool:
    return backend.ready and ("cpu" in backend.hardware or hardware.accelerator in backend.hardware)


def _check(  # noqa: PLR0911, PLR0913, PLR0917 - one return per reason; the arguments of `plan`
    task: TaskSpec,
    descriptor: ShapeDescriptor,
    rung: RungDescriptor,
    hardware: HardwareProfile,
    registry: Registry,
    backends: Mapping[str, Capabilities],
    family: str,
    *,
    precision: Quant | None = None,
) -> _Check:
    pinned = family != "auto" and rung.model_ref is not None
    if pinned and _family(descriptor, rung) != family:
        return _Check(blocked="not_available")
    if rung.min_milestone not in _BUILT and rung.kind not in _BUILT_KINDS:
        return _Check(blocked="not_available" if pinned else "not_implemented")
    method = method_of(descriptor, rung)
    offering = [backends[name] for name in sorted(backends) if method in backends[name].methods]
    if pinned and not any(_runs_here(b, hardware) for b in offering):
        return _Check(blocked="not_available")
    entry = None
    if rung.model_ref is not None:
        entry = next((e for e in registry.entries if e.id == rung.model_ref), None)
        if entry is None or not entry.verified:
            return _Check(blocked="unverified_model")
        if (entry.params_total or 0) > min(task.limits.max_params, MAX_PARAMS):
            return _Check(blocked="does_not_fit")
    if not offering:
        return _Check(blocked="backend_missing")
    allowed = [b for b in offering if _allowed(task, b)]
    if not allowed:
        return _Check(blocked="privacy")
    usable = sorted(
        (b for b in allowed if _runs_here(b, hardware)),
        key=lambda b: (b.data_leaves_machine, b.name),
    )
    if not usable:
        return _Check(blocked="backend_missing")
    fit = None
    if entry is not None and entry.memory_mb:
        quant: Quant = precision or "fp32"
        if precision is None and entry.kind is ModelKind.GENERATIVE:
            quant = "q4" if needs_four_bit(entry.params_total) else "fp16"
        fit = fits(entry, quant, hardware)
        limit = task.limits.max_memory_mb
        if not fit.fits or (
            precision is not None and limit is not None and entry.memory_mb[quant] > limit
        ):
            return _Check(fit=fit, blocked="does_not_fit")
    return _Check(backend=usable[0].name, fit=fit)


def plan_embedding_benchmark(
    task: TaskSpec,
    hardware: HardwareProfile,
    registry: Registry,
    backend: Capabilities,
    model_id: str,
) -> PlanRung:
    """Check the explicit replay encoder without adding it to the ordinary ladder."""
    entry = registry.resolve_for_job(model_id)
    if entry.kind is not ModelKind.EMBEDDING or task.shape not in entry.shapes:
        raise SubledgerError(ErrorCode.E_VALIDATION, "The benchmark needs a Classify encoder.")
    descriptor = get_descriptor(task.shape, task.plugin)
    reference = next(rung for rung in descriptor.ladder if rung.kind is RungKind.EMBEDDING_HEAD)
    rung = reference.model_copy(update={"model_ref": entry.id})
    checked = _check(
        task, descriptor, rung, hardware, registry, {backend.name: backend}, "auto",
        precision="fp16",
    )  # fmt: skip
    return PlanRung(
        rung=rung,
        backend=checked.backend,
        est_quote_micro_usd=0 if checked.backend else None,
        fit=checked.fit,
        status="blocked" if checked.blocked else "later",
        reason=checked.blocked or "",
    )


def _meets_gate(task: TaskSpec, latest: RunSummary, comparators: Sequence[RunSummary]) -> bool:
    """Every floor, the filed share and the margin over the best comparator.

    A missing metric is not met.
    """
    values = {**latest.dev_metrics, latest.primary_metric: latest.dev_primary}
    if any(name not in values or values[name] < low for name, low in task.gate.floors.items()):
        return False
    filed = values.get("coverage")
    if filed is None or filed <= 0 or filed < task.gate.coverage:
        return False
    best = max((run.dev_primary for run in comparators), default=None)
    return best is None or latest.dev_primary >= best + task.gate.baseline_margin


def _saturated(runs: Sequence[RunSummary], rule: PlannerRule) -> bool:
    values = [run.dev_primary for run in runs]
    if len(values) < rule.window:
        return False
    before = values[: -rule.window]
    gain = max(values[-rule.window :]) - (max(before) if before else values[0])
    return gain < rule.min_gain


def _plateau(runs: Mapping[int, Sequence[RunSummary]], rule: PlannerRule) -> bool:
    best = [max(run.dev_primary for run in runs[order]) for order in sorted(runs)]
    if len(best) <= rule.plateau_rungs:
        return False
    return max(best) - max(best[: -rule.plateau_rungs]) < rule.min_gain


def plateaued(history: Sequence[RunSummary], rule: PlannerRule | None = None) -> bool:
    """Whether the last rungs of `history`, which holds model runs only, stopped gaining."""
    runs: dict[int, list[RunSummary]] = {}
    for run in history:
        runs.setdefault(run.rung_order, []).append(run)
    return _plateau(runs, rule or PlannerRule())


def _next(
    task: TaskSpec,
    candidates: Sequence[int],
    comparators: Sequence[RunSummary],
    history: Sequence[RunSummary],
    rule: PlannerRule,
) -> tuple[int | None, bool]:
    """The next rung order and whether a plateau stopped the climb."""
    if not candidates:
        return None, False
    runs = {
        order: [run for run in history if run.rung_order == order]
        for order in candidates
        if any(run.rung_order == order for run in history)
    }
    if not runs:
        return candidates[0], False
    current = max(runs)
    if _meets_gate(task, runs[current][-1], comparators):
        return None, False
    if _plateau(runs, rule):
        return None, True
    if not _saturated(runs[current], rule):
        return current, False
    return next((order for order in candidates if order > current), None), False


def plan(  # noqa: PLR0913, PLR0917 - the SPEC-011 signature
    task: TaskSpec,
    data: DataProfile,
    hardware: HardwareProfile,
    registry: Registry,
    history: Sequence[RunSummary],
    backends: Mapping[str, Capabilities],
    *,
    family: str = "auto",
    rule: PlannerRule | None = None,
) -> Plan:
    """Return every rung of the ladder with its status, and the rung to train next.

    `family` is `auto` or one pinned family. `history` is in the order the runs were made.
    `data` is part of the contract; no M1 rule reads it.
    """
    descriptor = get_descriptor(task.shape, task.plugin)
    checks = [
        _check(task, descriptor, rung, hardware, registry, backends, family)
        for rung in descriptor.ladder
    ]
    pairs = list(zip(descriptor.ladder, checks, strict=True))
    candidates = [r.order for r, c in pairs if r.model_ref is not None and c.blocked is None]
    comparator_orders = {r.order for r in descriptor.ladder if r.model_ref is None}
    comparators = [run for run in history if run.rung_order in comparator_orders]
    next_order, plateau = _next(task, candidates, comparators, history, rule or PlannerRule())
    rungs = [
        PlanRung(
            rung=rung,
            backend=check.backend,
            # Every backend of this milestone is local, so a run costs nothing.
            est_quote_micro_usd=0 if check.backend is not None else None,
            fit=check.fit,
            status="blocked" if check.blocked else "next" if rung.order == next_order else "later",
            reason=check.blocked or "",
        )
        for rung, check in pairs
    ]
    return Plan(
        task=task.name,
        task_spec_hash=spec_hash(task),
        hardware=hardware,
        rungs=rungs,
        next_order=next_order,
        plateau_reached=plateau,
    )
