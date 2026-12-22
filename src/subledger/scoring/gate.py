"""The gate as a pure function of the report (SPEC-007 section 1.4)."""

from subledger.scoring.models import GateInputs, GateResult, RungRow

__all__ = ["replay_gate"]


def replay_gate(
    inputs: GateInputs,
    candidate: RungRow,
    comparators: list[RungRow],
    n_holdout: int,
    n_units: int,
) -> GateResult:
    """Return the verdict. Pure; the candidate never counts as a comparator (REQ-007-36)."""
    raise NotImplementedError
