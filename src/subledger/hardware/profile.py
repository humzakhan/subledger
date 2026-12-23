"""The hardware profile of one machine (SPEC-010 section 1.3)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from subledger.core.types import UtcTimestamp

__all__ = ["HardwareFacts", "HardwareProfile"]


class HardwareFacts(BaseModel):
    """What detection finds, and what `SUBLEDGER_HARDWARE` may replace."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    os: Literal["darwin", "linux", "windows"]
    arch: str  # platform.machine()
    accelerator: Literal["mlx", "cuda", "cpu"]  # what the machine could use
    accelerator_ready: bool  # the software for it is installed
    cpu_cores: int = Field(ge=1)
    ram_mb: int = Field(ge=0)  # 0 when unknown
    ram_known: bool
    vram_mb: int | None = Field(ge=0)  # first NVIDIA GPU, when accelerator == "cuda"


class HardwareProfile(HardwareFacts):
    """The facts plus the time they were found."""

    detected_at: UtcTimestamp
