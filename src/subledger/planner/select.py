"""Pick the rung of a plan that `--rung` names, and the backend that trains it (REQ-013-42)."""

from collections.abc import Mapping
from typing import Final

from subledger.backends.base import Capabilities
from subledger.core.errors import ErrorCode, SubledgerError
from subledger.planner.models import Plan, PlanRung
from subledger.planner.plan import method_of
from subledger.shapes.descriptors import ShapeDescriptor

__all__ = ["backend_of", "serving_rung"]

_REFUSALS: Final = {
    "privacy": ErrorCode.E_PRIVACY_REFUSED,
    "unverified_model": ErrorCode.E_MODEL_UNVERIFIED,
}


def serving_rung(plan: Plan, descriptor: ShapeDescriptor, wanted: str) -> PlanRung:
    """The rung `wanted` names: a method, a model id of the ladder, or `auto`."""
    if wanted == "auto":
        if plan.next_order is None:
            message = "The plan has no rung left to try: see `task plan`."
            raise SubledgerError(ErrorCode.E_VALIDATION, message)
        return next(item for item in plan.rungs if item.rung.order == plan.next_order)
    named = [
        item
        for item in plan.rungs
        if wanted in (method_of(descriptor, item.rung), item.rung.model_ref)
    ]
    if not named:
        message = "--rung is `auto`, a training method or a model id of the ladder."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    return next((item for item in named if item.status != "blocked"), named[0])


def backend_of(item: PlanRung, method: str, offered: Mapping[str, Capabilities]) -> str:
    """The backend of a rung. A blocked rung is refused with its reason.

    When an offered backend has the method but is not ready, the refusal is that backend's own.
    """
    if item.backend is None:
        if item.reason == "backend_missing":
            for name, capabilities in sorted(offered.items()):
                if method in capabilities.methods and not capabilities.ready:
                    raise SubledgerError(
                        ErrorCode.E_BACKEND_UNAVAILABLE,
                        f"{name} is not ready.",
                        capabilities.not_ready_reason,
                    )
        code = _REFUSALS.get(item.reason, ErrorCode.E_BACKEND_UNAVAILABLE)
        name = item.rung.model_ref or item.rung.kind.value
        raise SubledgerError(code, f"The rung {name} cannot run here: {item.reason}.")
    return item.backend
