"""Does a model fit this machine (SPEC-010 section 1.3)."""

from pydantic import BaseModel, ConfigDict

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.hardware.profile import HardwareProfile
from subledger.registry.models import ModelEntry, Quant

__all__ = ["FitResult", "fits"]


class FitResult(BaseModel):
    """The arithmetic of one fit check, in MB."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    fits: bool
    needed_mb: int
    available_mb: int
    headroom_pct: int


def fits(
    entry: ModelEntry, quant: Quant, profile: HardwareProfile, *, headroom_pct: int = 20
) -> FitResult:
    """Compare the memory the entry needs, plus headroom, with what the machine has."""
    memory_mb = entry.memory_mb.get(quant)
    if memory_mb is None:
        message = f"Model {entry.id} lists no memory need for quantisation {quant}."
        raise SubledgerError(ErrorCode.E_VALIDATION, message)
    needed = -(-memory_mb * (100 + headroom_pct) // 100)  # ceil without a float
    vram_mb = profile.vram_mb if profile.accelerator == "cuda" else None
    available = vram_mb or profile.ram_mb
    return FitResult(
        fits=needed <= available,
        needed_mb=needed,
        available_mb=available,
        headroom_pct=headroom_pct,
    )
