"""The checks by name (SPEC-005 section 1.5)."""

from typing import Final

from subledger.checks.base import Check
from subledger.checks.builtin.label_in_set import LabelInSet
from subledger.checks.builtin.money_wellformed import MoneyWellformed
from subledger.checks.builtin.schema_valid import SchemaValid
from subledger.core.errors import ErrorCode, SubledgerError

__all__ = ["CHECKS", "get_check", "list_checks"]

# The one registry SPEC-005 names. Only tests add to it.
CHECKS: Final[dict[str, type[Check]]] = {
    SchemaValid.name: SchemaValid,
    LabelInSet.name: LabelInSet,
    MoneyWellformed.name: MoneyWellformed,
}


def list_checks() -> list[str]:
    return sorted(CHECKS)


def get_check(name: str) -> type[Check]:
    """Return the check called `name`, or raise `E_CHECK_UNKNOWN`."""
    check = CHECKS.get(name)
    if check is None:
        hint = f"Known checks: {', '.join(list_checks())}."
        raise SubledgerError(ErrorCode.E_CHECK_UNKNOWN, "No check with that name.", hint)
    return check
