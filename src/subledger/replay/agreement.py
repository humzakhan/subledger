"""The lookup-route cap of a challenger that leaves lookup answers alone (SPEC-016 section 1.14).

It returns a status and no count. A status that a cell under five would decide is withheld.
"""

from collections.abc import Sequence
from fractions import Fraction
from typing import Final, Literal

CapStatus = Literal["feasible", "infeasible", "unavailable"]

_SMALL: Final = 5


def lookup_cap_status(rows: Sequence[tuple[bool, bool]], limit: Fraction) -> CapStatus:
    """Say whether any filing of model rows could keep the filed errors within `limit`.

    `rows` holds `(is_lookup, right)` for every filed lookup row and every model row. The best
    case files the right model rows and no wrong one.
    """
    lookup = [right for is_lookup, right in rows if is_lookup]
    model = [right for is_lookup, right in rows if not is_lookup]
    errors, correct = lookup.count(False), model.count(True)
    cells = (errors, lookup.count(True), correct, model.count(False))
    if any(0 < cell < _SMALL for cell in cells):
        return "unavailable"
    return "feasible" if errors <= limit * (len(lookup) + correct) else "infeasible"
