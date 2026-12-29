"""Encoder registry rules (SPEC-017 1.4, REQ-017-22). Every entry here is the real registry or a
synthetic copy of it."""

import pytest

from subledger.core.errors import ErrorCode, SubledgerError
from subledger.registry.loader import Registry, load_registry
from subledger.registry.models import ModelKind


def test_req_017_22_unverified_encoder_is_refused() -> None:
    """REQ-017-22: an encoder entry MUST be verified before a job may use it, and a job for an
    unverified encoder MUST be refused."""
    real = load_registry()
    encoders = [entry for entry in real.entries if entry.kind is ModelKind.ENCODER]
    assert encoders, "the registry defines at least one encoder"

    # The encoder the build targets is verified, so a job may resolve it.
    verified = next(entry for entry in encoders if entry.id == "modernbert-base")
    assert verified.verified
    assert real.resolve_for_job("modernbert-base").id == "modernbert-base"

    # The same entry made unverified must be refused for a job with `E_MODEL_UNVERIFIED`.
    unverified = Registry(
        tuple(
            entry.model_copy(update={"verified": False, "verified_on": None})
            if entry.id == "modernbert-base"
            else entry
            for entry in real.entries
        )
    )
    with pytest.raises(SubledgerError) as caught:
        unverified.resolve_for_job("modernbert-base")
    assert caught.value.code is ErrorCode.E_MODEL_UNVERIFIED
