"""The fit arithmetic (SPEC-010 section 1.3). The model and the profiles are synthetic."""

import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.hardware.fit import fits
from subledger.hardware.profile import HardwareProfile
from subledger.registry.models import ModelEntry

_ENTRY = ModelEntry.model_validate(
    {
        "id": "synthetic-model",
        "family": "synthetic",
        "kind": "generative",
        "shapes": ["classify"],
        "source": "unverified",
        "revision": None,
        "params_total": None,
        "params_active": None,
        "licence": "unverified",
        "licence_url": None,
        "memory_mb": {"q4": 1001},
        "verified": False,
        "verified_on": None,
    }
)
_PROFILE = HardwareProfile(
    os="linux",
    arch="x86_64",
    accelerator="cpu",
    accelerator_ready=True,
    cpu_cores=4,
    ram_mb=1202,
    ram_known=True,
    vram_mb=None,
    detected_at="2026-12-23T00:00:00Z",
)


def test_req_010_13_fit_arithmetic() -> None:
    """REQ-010-13: `fits` MUST compute `needed_mb` as `ceil(memory_mb * (100 + headroom_pct) /
    100)` with integers, compare it with `available_mb`, and raise `E_VALIDATION` for a
    quantisation the entry does not list."""
    # 1001 * 120 / 100 = 1201.2, so 1202.
    result = fits(_ENTRY, "q4", _PROFILE)
    assert (result.fits, result.needed_mb, result.available_mb, result.headroom_pct) == (
        True,
        1202,
        1202,
        20,
    )
    assert not fits(_ENTRY, "q4", _PROFILE.model_copy(update={"ram_mb": 1201})).fits
    assert fits(_ENTRY, "q4", _PROFILE, headroom_pct=0).needed_mb == 1001

    cuda = _PROFILE.model_copy(update={"accelerator": "cuda", "vram_mb": 1000})
    assert (fits(_ENTRY, "q4", cuda).available_mb, fits(_ENTRY, "q4", cuda).fits) == (1000, False)

    unknown = _PROFILE.model_copy(update={"ram_mb": 0, "ram_known": False})
    assert (fits(_ENTRY, "q4", unknown).fits, fits(_ENTRY, "q4", unknown).available_mb) == (
        False,
        0,
    )

    with pytest.raises(SubledgerError) as caught:
        fits(_ENTRY, "fp16", _PROFILE)
    assert caught.value.code is ErrorCode.E_VALIDATION
